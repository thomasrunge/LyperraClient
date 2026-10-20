# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import base64
from enum import Enum, auto
import hashlib
import requests
from typing import Any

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


class RestApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None, payload: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class RestClient:

    def __init__(self, base_url: str, user_agent: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.verify_ssl: bool = True
        self.timeout: float = 30.0
        self.session: requests.Session = requests.Session()
        if user_agent:
            self.session.headers.update({'User-Agent': user_agent})
        self.auth_token: str | None = None
        self.tags_mapping: dict[str, str] = {}

    def __enter__(self) -> "RestClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.auth_token:
            try:
                self.logout()
            except RestApiError:
                pass

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def _headers(self) -> dict:
        headers = {"Accept": "application/json", "X-Version": "2"}
        if self.auth_token:
            headers["authToken"] = self.auth_token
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

    def login(self, login_id: str, password: str) -> str:
        template = self._request("GET", "/login").json()
        login_type = template["loginType"]
        nonce = template["nonce"]

        if login_type == "ActiveDirectory":
            raw = f"{login_id}{nonce}{password}"
            secret = base64.b64encode(raw.encode("utf-8")).decode("ascii")
        elif login_type == "Internal":
            password_hash = hashlib.sha512(password.encode("utf-8")).hexdigest()
            raw = f"{login_id}{nonce}{password_hash}"
            secret = hashlib.sha512(raw.encode("utf-8")).hexdigest()
        else:
            raise RestApiError(f"Unknown login type: {login_type}")

        body = {"loginType": login_type, "nonce": nonce, "secret": secret}
        result = self._request("POST", "/login", json=body).json()

        token = result.get("token")
        if not token:
            raise RestApiError("Login didn't provide an authToken", payload=result)

        self.auth_token = token

        tags = self.get_contacts_tags()
        for tag in tags:
            self.tags_mapping[tag.name] = tag.id

        return token

    def logout(self) -> None:
        if not self.auth_token:
            return
        self.session.request(
            "DELETE",
            self._url("/login"),
            headers={**self._headers(), "authToken": self.auth_token},
            timeout=self.timeout,
            verify=self.verify_ssl,
        )
        self.auth_token = None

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
