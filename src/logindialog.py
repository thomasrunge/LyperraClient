# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtWidgets import QLineEdit, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout


class LoginDialog(QDialog):
    def __init__(self, parent=None, login_id: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Anmeldung")

        self.edit_login = QLineEdit(login_id)
        self.edit_login.setPlaceholderText("Login-ID")

        self.edit_password = QLineEdit()
        self.edit_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.edit_password.setPlaceholderText("Passwort")

        form = QFormLayout()
        form.addRow("Login-ID:", self.edit_login)
        form.addRow("Passwort:", self.edit_password)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        if login_id:
            self.edit_password.setFocus()
        else:
            self.edit_login.setFocus()

    def get_credentials(self) -> tuple[str, str]:
        return self.edit_login.text().strip(), self.edit_password.text()
