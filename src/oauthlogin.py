# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QTimer, QUrl, QUrlQuery, Signal
from PySide6.QtNetworkAuth import QOAuthOobReplyHandler
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestJob, QWebEngineUrlScheme, QWebEngineUrlSchemeHandler
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QDialog, QVBoxLayout


SCHEME = "starface-app"
REDIRECT_URI = f"{SCHEME}://login"


def register_scheme() -> None:
    if QWebEngineUrlScheme.schemeByName(SCHEME.encode("ascii")).name():
        return

    scheme = QWebEngineUrlScheme(SCHEME.encode("ascii"))
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    scheme.setFlags(QWebEngineUrlScheme.Flag.SecureScheme)
    QWebEngineUrlScheme.registerScheme(scheme)


class EmbeddedReplyHandler(QOAuthOobReplyHandler):
    def __init__(self, redirect_uri: str, parent=None):
        super().__init__(parent)
        self._redirect_uri = redirect_uri

    def callback(self) -> str:
        return self._redirect_uri

    def handle_redirect(self, url: QUrl) -> None:
        query = QUrlQuery(url)
        callback_data = {
            key: value
            for key, value in query.queryItems(QUrl.ComponentFormattingOption.FullyDecoded)
        }
        self.callbackReceived.emit(callback_data)


class _SchemeHandler(QWebEngineUrlSchemeHandler):
    redirected = Signal(QUrl)

    def requestStarted(self, job: QWebEngineUrlRequestJob) -> None:
        url = job.requestUrl()
        if url.host() != "login" or not _has_oauth_response(url):
            job.fail(QWebEngineUrlRequestJob.Error.UrlNotFound)
            return

        buffer = QBuffer(job)
        buffer.setData(QByteArray(b"<html><body>Login complete. You can close this window.</body></html>"))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        job.reply(b"text/html", buffer)
        QTimer.singleShot(0, lambda url=url: self.redirected.emit(url))


class _LoginPage(QWebEnginePage):
    redirected = Signal(QUrl)

    def acceptNavigationRequest(self, url: QUrl, navigation_type, is_main_frame: bool) -> bool:
        if is_main_frame and url.scheme() == SCHEME and url.host() == "login" and _has_oauth_response(url):
            QTimer.singleShot(0, lambda url=url: self.redirected.emit(url))
            return False
        return super().acceptNavigationRequest(url, navigation_type, is_main_frame)


def _has_oauth_response(url: QUrl) -> bool:
    query = QUrlQuery(url)
    return query.hasQueryItem("code") or query.hasQueryItem("error")


class LoginDialog(QDialog):
    redirected = Signal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STARFACE Anmeldung")
        self.resize(900, 700)
        self._redirect_received = False

        self.view = QWebEngineView(self)
        self.profile = QWebEngineProfile()
        self.scheme_handler = _SchemeHandler(self.profile)
        self.profile.installUrlSchemeHandler(SCHEME.encode("ascii"), self.scheme_handler)
        self.page = _LoginPage(self.profile, self.view)
        self.profile.setParent(self.page)
        self.view.setPage(self.page)
        self.page.redirected.connect(self.redirected)
        self.scheme_handler.redirected.connect(self.redirected)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

    def open_login(self, url: QUrl) -> None:
        self.view.load(url)