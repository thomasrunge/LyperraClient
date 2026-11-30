# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

# https://knowledge.starface.de/display/SWD/Beschreibung+der+REST+Schnittstelle

import asyncio
from enum import Enum, auto
import requests
from typing import Any, Callable
from urllib.parse import urljoin, urlsplit

from PySide6.QtCore import QDateTime, QObject, QUrl, QUrlQuery
from PySide6.QtNetworkAuth import QOAuth2AuthorizationCodeFlow
from oauthlogin import REDIRECT_URI, EmbeddedReplyHandler, LoginDialog

from rest_types import PhoneAssignment, User, Contact, ContactList, Sortdirection, Tag


class AddressBook(Enum):
    ALL = auto()
    PUBLIC = auto()
    LOCAL = auto()
    PRIVATE = auto()

ADDRESSBOOK_NAMES = {
    AddressBook.ALL: "folder/all",
    AddressBook.PUBLIC: "folder/all",
    AddressBook.LOCAL: "folder/users",
    AddressBook.PRIVATE: "folder/private",
}


# Client of the official STARFACE desktop app: public (no secret), PKCE, fixed redirect URI.
# "rest-client" from the documentation requires a per-PBX secret (see Server -> Status).
OAUTH_CLIENT_ID = "windows-app"
OAUTH_SCOPE = "pbx-login"
# RFC 6749, Abschnitt 5.2: Diese Fehlercodes bedeuten, dass Token oder Client ungültig sind.
# Andere Fehler (server_error, temporarily_unavailable, Netzwerk) sind vorübergehend.
OAUTH_REJECTION_ERRORS = {"invalid_grant", "invalid_client", "unauthorized_client"}


class RestApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None, payload: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class OAuthRejectedError(RestApiError):
    """Der Server hat die OAuth-Anfrage abgelehnt (z. B. invalid_grant), im Gegensatz zu
    Netzwerkfehlern oder Timeouts, bei denen ein erneuter Versuch später gelingen kann."""


class RestClient:

    def __init__(
        self,
        base_url: str,
        user_agent: str | None = None,
        *,
        refresh_token: str | None = None,
        on_refresh_token: Callable[[str], None] | None = None,
        login_timeout: float = 300.0,
        log: Callable[[str, str], None] | None = None,
        parent: QObject | None = None,
    ):
        self._log = log
        self.base_url = base_url.rstrip("/")
        parsed_url = urlsplit(self.base_url)
        self.server_root = f"{parsed_url.scheme}://{parsed_url.netloc}"
        self.verify_ssl: bool = True
        self.timeout: tuple[float, float] = (5.0, 30.0)
        self.session: requests.Session = requests.Session()
        if user_agent:
            self.session.headers.update({'User-Agent': user_agent})
        self.oauth_client_id = OAUTH_CLIENT_ID
        self.oauth_redirect_uri = REDIRECT_URI
        self.oauth_scope = OAUTH_SCOPE
        self.login_timeout = login_timeout
        self.oauth_metadata: dict[str, Any] | None = None
        self.token_endpoint: str | None = None
        self.authorization_endpoint: str | None = None
        self.revocation_endpoint: str | None = None
        self._login_id: str | None = None
        self._login_future: asyncio.Future | None = None
        self._on_refresh_token = on_refresh_token
        self._parent = parent
        self._login_dialog: LoginDialog | None = None
        self.tags_mapping: dict[str, str] = {}
        self.oauth = QOAuth2AuthorizationCodeFlow(parent)
        self.oauth.setClientIdentifier(self.oauth_client_id)
        self.oauth.setScope(self.oauth_scope)
        self.oauth.setPkceMethod(QOAuth2AuthorizationCodeFlow.PkceMethod.S256)
        self.oauth.setAutoRefresh(True)
        if refresh_token:
            self.oauth.setRefreshToken(refresh_token)
        if self._on_refresh_token:
            self.oauth.refreshTokenChanged.connect(self._on_refresh_token)
        self.reply_handler = EmbeddedReplyHandler(self.oauth_redirect_uri, self.oauth)
        self.oauth.setReplyHandler(self.reply_handler)
        self.oauth.authorizeWithBrowser.connect(self._open_browser)

    @property
    def is_logged_in(self) -> bool:
        return bool(self.oauth.token())

    @property
    def needs_login(self) -> bool:
        # nach einem längeren Ausfall kann das Access-Token abgelaufen sein
        if not self.oauth.token() or not self.tags_mapping:
            return True
        expiration = self.oauth.expirationAt()
        return expiration.isValid() and expiration <= QDateTime.currentDateTime().addSecs(30)

    @property
    def auth_token(self) -> str | None:
        return self.oauth.token() or None

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def _headers(self) -> dict:
        headers = {"Accept": "application/json"}
        if self.oauth.token():
            headers["Authorization"] = f"Bearer {self.oauth.token()}"
        return headers

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        response = self.session.request(
            method,
            self._url(path),
            headers=self._headers(),
            timeout=self.timeout,
            verify=self.verify_ssl,
            **kwargs,
        )
        if response.status_code >= 400:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            raise RestApiError(
                f"{method} {path} failed: HTTP {response.status_code}",
                status_code=response.status_code,
                payload=payload,
            )
        return response

    def _discover_oauth(self) -> None:
        metadata_url = f"{self.server_root}/.well-known/openid-configuration"
        try:
            response = self.session.request(
                "GET",
                metadata_url,
                headers={"Accept": "application/json"},
                timeout=self.timeout,
                verify=self.verify_ssl,
            )
            if response.status_code != 200:
                raise RestApiError(
                    f"OAuth discovery failed: HTTP {response.status_code}",
                    status_code=response.status_code,
                )
            metadata = response.json()
        except requests.RequestException as exc:
            raise RestApiError("Could not retrieve OAuth configuration") from exc
        except ValueError as exc:
            raise RestApiError("OAuth configuration is not valid JSON") from exc

        if (
            not isinstance(metadata, dict)
            or not isinstance(metadata.get("token_endpoint"), str)
            or not metadata["token_endpoint"]
            or not isinstance(metadata.get("authorization_endpoint"), str)
            or not metadata["authorization_endpoint"]
        ):
            raise RestApiError("OAuth configuration is missing authorization or token endpoint", payload=metadata)

        self.oauth_metadata = metadata
        self.token_endpoint = urljoin(metadata_url, metadata["token_endpoint"])
        self.authorization_endpoint = urljoin(metadata_url, metadata["authorization_endpoint"])
        self.oauth.setTokenUrl(QUrl(self.token_endpoint))
        self.oauth.setAuthorizationUrl(QUrl(self.authorization_endpoint))
        revocation_endpoint = metadata.get("revocation_endpoint")
        self.revocation_endpoint = (
            urljoin(metadata_url, revocation_endpoint) if isinstance(revocation_endpoint, str) else None
        )

    async def _wait_for_oauth(self, start: Callable[[], Any], success_signal, label: str) -> None:
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._login_future = future

        def succeed(*args: Any) -> None:
            if not future.done():
                future.set_result(None)

        def fail(message: str, *, rejected: bool) -> None:
            if not future.done():
                error_class = OAuthRejectedError if rejected else RestApiError
                future.set_exception(error_class(message))

        # Meldet der Server einen OAuth-Fehler, sendet Qt zuerst serverReportedErrorOccurred und danach
        # requestFailed (das dann nichts mehr bewirkt). Ohne OAuth-Fehler (Netzwerk, 5xx-Seite) kommt nur
        # requestFailed, das gilt als vorübergehend.
        def request_failed(error: Any) -> None:
            fail(f"OAuth {label} failed: {error}", rejected=False)

        def server_error(error: str, description: str, uri: QUrl) -> None:
            details = ": ".join(part for part in (error, description) if part)
            fail(f"OAuth {label} failed: {details or uri.toString()}", rejected=error in OAUTH_REJECTION_ERRORS)

        connections = (
            (success_signal, succeed),
            (self.oauth.requestFailed, request_failed),
            (self.oauth.serverReportedErrorOccurred, server_error),
        )
        for signal, callback in connections:
            signal.connect(callback)
        try:
            start()
            try:
                await asyncio.wait_for(future, self.login_timeout)
            except asyncio.TimeoutError as exc:
                raise RestApiError(f"OAuth {label} timed out") from exc
        finally:
            for signal, callback in connections:
                try:
                    signal.disconnect(callback)
                except (RuntimeError, TypeError):
                    pass
            if self._login_future is future:
                self._login_future = None

    def log(self, message: str) -> None:
        if self._log:
            self._log("REST", message)

    def _open_browser(self, url: QUrl) -> None:
        if self._login_id:
            query = QUrlQuery(url)
            query.addQueryItem("login_hint", self._login_id)
            url.setQuery(query)
        url_text = url.toString(QUrl.ComponentFormattingOption.FullyEncoded)
        self.log(f"opening embedded OAuth login: {url_text}")
        dialog = LoginDialog(self._parent)
        self._login_dialog = dialog
        dialog.redirected.connect(self._handle_embedded_redirect)
        dialog.rejected.connect(self._embedded_login_cancelled)
        dialog.open_login(url)
        dialog.show()

    def _handle_embedded_redirect(self, url: QUrl) -> None:
        if self._login_dialog is None or self._login_dialog._redirect_received:
            return
        self._login_dialog._redirect_received = True
        self.reply_handler.handle_redirect(url)
        if self._login_dialog:
            self._login_dialog.accept()

    def _embedded_login_cancelled(self) -> None:
        if self._login_future and not self._login_future.done():
            self._login_future.set_exception(RestApiError("OAuth browser login cancelled"))

    async def _authorize(self) -> None:
        try:
            await self._wait_for_oauth(self.oauth.grant, self.oauth.granted, "browser login")
        finally:
            if self._login_dialog:
                self._login_dialog.close()
                self._login_dialog.deleteLater()
                self._login_dialog = None

    async def login(self, login_id: str) -> str:
        self._login_id = login_id
        self.tags_mapping.clear()
        self._discover_oauth()
        self.log(f"OAuth authorization endpoint: {self.authorization_endpoint}")

        if self.oauth.refreshToken():
            self.log("using stored refresh token")
            try:
                await self._wait_for_oauth(self.oauth.refreshTokens, self.oauth.tokenChanged, "token refresh")
            except OAuthRejectedError as ex:
                self.log(f"stored refresh token rejected: {ex}")
                self.oauth.setToken("")
                self.oauth.setRefreshToken("")
                await self._authorize()
            # Andere RestApiError (Netzwerk, Timeout) gehen an den Aufrufer, das Refresh-Token bleibt
            # erhalten und wird beim nächsten Login-Versuch erneut verwendet.
        else:
            await self._authorize()

        tags = self.get_contacts_tags()
        for tag in tags:
            self.tags_mapping[tag.name] = tag.id
        return self.oauth.token()

    def logout(self, revoke: bool = True) -> None:
        if self._login_future and not self._login_future.done():
            self._login_future.cancel()
        if self._login_dialog:
            self._login_dialog.close()
            self._login_dialog.deleteLater()
            self._login_dialog = None
        refresh_token = self.oauth.refreshToken()
        if revoke and refresh_token and self.revocation_endpoint:
            try:
                self.session.request(
                    "POST",
                    self.revocation_endpoint,
                    data={
                        "client_id": self.oauth_client_id,
                        "token": refresh_token,
                        "token_type_hint": "refresh_token",
                    },
                    headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
                    timeout=self.timeout,
                    verify=self.verify_ssl,
                )
            except requests.RequestException:
                pass
        if not revoke and self._on_refresh_token:
            try:
                self.oauth.refreshTokenChanged.disconnect(self._on_refresh_token)
            except (RuntimeError, TypeError):
                pass
        self.oauth.setToken("")
        self.oauth.setRefreshToken("")
        self._login_id = None
        self.tags_mapping.clear()

    def get_tag_by_addressbook_type(self, type: AddressBook):
        return {"id": self.get_tag_id_by_addressbook_type(type), "name": ADDRESSBOOK_NAMES[type]}

    def get_tag_id_by_addressbook_type(self, type: AddressBook):
        return self.tags_mapping[ADDRESSBOOK_NAMES[type]]

    def get_contacts(
        self,
        *,
        user_id: str | None = None,
        tag: AddressBook | None = None,
        search_terms: str | None = None,
        page: int | None = None,
        pagesize: int | None = None,
        sort: str | None = None,
        sortdirection: Sortdirection | None = None,
    ) -> ContactList:
        params: dict[str, Any] = {}
        if user_id is not None:
            params["userId"] = user_id
        if tag:
            params["tags"] = [self.get_tag_id_by_addressbook_type(tag), ]
        if search_terms:
            params["searchTerms"] = search_terms
        if page is not None:
            params["page"] = page
        if pagesize is not None:
            params["pagesize"] = pagesize
        if sort:
            params["sort"] = sort
        if sortdirection:
            params["sortdirection"] = sortdirection.value

        data = self._request("GET", "/contacts", params=params)
        data.raise_for_status()
        return ContactList.model_validate(data.json())

    def get_contact(self, contact_id: str) -> Contact:
        response = self._request("GET", f"/contacts/{contact_id}")
        response.raise_for_status()
        return Contact.model_validate(response.json())

    def update_contact(self, contact: Contact) -> Contact:
        response = self._request("PUT", f"/contacts/{contact.id}", json=contact.model_dump(mode="json"))
        response.raise_for_status()
        return Contact.model_validate(response.json())

    def new_contact(self, contact: Contact) -> Contact:
        result = self._request("POST", "/contacts", json=contact.model_dump(mode="json"))
        result.raise_for_status()
        return Contact.model_validate(result.json())

    def del_contact(self, contact_id: str):
        result = self._request("DELETE", f"/contacts/{contact_id}")
        result.raise_for_status()

    def get_contacts_tags(self, *, user_id: str | None = None) -> list[Tag]:
        params: dict[str, Any] = {}
        if user_id is not None:
            params["userId"] = user_id

        data = self._request("GET", "/contacts/tags", params=params)
        data.raise_for_status()
        return [Tag.model_validate(item) for item in data.json()]

    def get_own_user(self) -> User:
        data = self._request("GET", "/users/me")
        data.raise_for_status()
        return User.model_validate(data.json())

    def get_assigned_phones(self, user_id: int) -> list[PhoneAssignment]:
        data = self._request("GET", f"/users/{user_id}/phoneconfig/phones")
        data.raise_for_status()
        return [PhoneAssignment.model_validate(item) for item in data.json()] if data else []

    def get_available_phones(self, *, only_active: bool = False) -> list[PhoneAssignment]:
        user = self.get_own_user()
        phones = self.get_assigned_phones(user.id)
        if only_active:
            return [p for p in phones if p.active]
        return phones
