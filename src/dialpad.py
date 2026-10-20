# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QToolButton, QDialog


class LDialpad(QDialog):
    button_clicked = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setupUi(self)

    def setupUi(self, Dialog):
        self.gridLayout = QGridLayout(Dialog)
        self.toolButton_keyboard_1 = QToolButton(Dialog)
        self.toolButton_keyboard_1.setText("1")
        self.toolButton_keyboard_1.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_1, 0, 0, 1, 1)
        self.toolButton_keyboard_2 = QToolButton(Dialog)
        self.toolButton_keyboard_2.setText("2")
        self.toolButton_keyboard_2.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_2, 0, 1, 1, 1)
        self.toolButton_keyboard_3 = QToolButton(Dialog)
        self.toolButton_keyboard_3.setText("3")
        self.toolButton_keyboard_3.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_3, 0, 2, 1, 1)
        self.toolButton_keyboard_4 = QToolButton(Dialog)
        self.toolButton_keyboard_4.setText("4")
        self.toolButton_keyboard_4.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_4, 1, 0, 1, 1)
        self.toolButton_keyboard_5 = QToolButton(Dialog)
        self.toolButton_keyboard_5.setText("5")
        self.toolButton_keyboard_5.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_5, 1, 1, 1, 1)
        self.toolButton_keyboard_6 = QToolButton(Dialog)
        self.toolButton_keyboard_6.setText("6")
        self.toolButton_keyboard_6.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_6, 1, 2, 1, 1)
        self.toolButton_keyboard_7 = QToolButton(Dialog)
        self.toolButton_keyboard_7.setText("7")
        self.toolButton_keyboard_7.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_7, 2, 0, 1, 1)
        self.toolButton_keyboard_8 = QToolButton(Dialog)
        self.toolButton_keyboard_8.setText("8")
        self.toolButton_keyboard_8.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_8, 2, 1, 1, 1)
        self.toolButton_keyboard_9 = QToolButton(Dialog)
        self.toolButton_keyboard_9.setText("9")
        self.toolButton_keyboard_9.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_9, 2, 2, 1, 1)
        self.toolButton_keyboard_stern = QToolButton(Dialog)
        self.toolButton_keyboard_stern.setText("*")
        self.toolButton_keyboard_stern.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_stern, 3, 0, 1, 1)
        self.toolButton_keyboard_0 = QToolButton(Dialog)
        self.toolButton_keyboard_0.setText("0")
        self.toolButton_keyboard_0.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_0, 3, 1, 1, 1)
        self.toolButton_keyboard_raute = QToolButton(Dialog)
        self.toolButton_keyboard_raute.setText("#")
        self.toolButton_keyboard_raute.clicked.connect(self.on_button_clicked)
        self.gridLayout.addWidget(self.toolButton_keyboard_raute, 3, 2, 1, 1)

    def on_button_clicked(self):
        sender = self.sender()
        number = sender.text()
        self.button_clicked.emit(number)
