# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'MainUI.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QApplication, QButtonGroup,
    QCheckBox, QComboBox, QDialogButtonBox, QFormLayout,
    QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QListView, QListWidget,
    QListWidgetItem, QMainWindow, QPushButton, QScrollArea,
    QSizePolicy, QSpacerItem, QSplitter, QTableView,
    QTextEdit, QToolButton, QVBoxLayout, QWidget)

from animatedstackedwidget import AnimatedStackedWidget
from avatartoolbutton import AvatarToolButton
from blinktoolbutton import BlinkToolButton
from delayedlineedit import DelayedLineEdit
from genericcontainer import GenericContainerWidget
from lbuttondelegate import HoverTrackingTableView
from ltoolbutton import LToolButton
import sf_rc

class Ui_LyperraClient(object):
    def setupUi(self, LyperraClient):
        if not LyperraClient.objectName():
            LyperraClient.setObjectName(u"LyperraClient")
        LyperraClient.resize(817, 884)
        icon = QIcon()
        icon.addFile(u":/SF/lyperra.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        LyperraClient.setWindowIcon(icon)
        self.centralwidget = QWidget(LyperraClient)
        self.centralwidget.setObjectName(u"centralwidget")
        self.horizontalLayout = QHBoxLayout(self.centralwidget)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.setSpacing(8)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout_13 = QHBoxLayout()
        self.horizontalLayout_13.setSpacing(0)
        self.horizontalLayout_13.setObjectName(u"horizontalLayout_13")
        self.toolButton_memyselfandi = AvatarToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu = QButtonGroup(LyperraClient)
        self.buttonGroup_hauptmenu.setObjectName(u"buttonGroup_hauptmenu")
        self.buttonGroup_hauptmenu.addButton(self.toolButton_memyselfandi)
        self.toolButton_memyselfandi.setObjectName(u"toolButton_memyselfandi")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.toolButton_memyselfandi.sizePolicy().hasHeightForWidth())
        self.toolButton_memyselfandi.setSizePolicy(sizePolicy)
        icon1 = QIcon()
        icon1.addFile(u":/SF/account.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_memyselfandi.setIcon(icon1)
        self.toolButton_memyselfandi.setIconSize(QSize(64, 64))
        self.toolButton_memyselfandi.setCheckable(True)
        self.toolButton_memyselfandi.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)

        self.horizontalLayout_13.addWidget(self.toolButton_memyselfandi)


        self.verticalLayout.addLayout(self.horizontalLayout_13)

        self.toolButton_aktive_telefonate = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_aktive_telefonate)
        self.toolButton_aktive_telefonate.setObjectName(u"toolButton_aktive_telefonate")
        sizePolicy.setHeightForWidth(self.toolButton_aktive_telefonate.sizePolicy().hasHeightForWidth())
        self.toolButton_aktive_telefonate.setSizePolicy(sizePolicy)
        icon2 = QIcon()
        icon2.addFile(u":/SF/phone_in_talk.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_aktive_telefonate.setIcon(icon2)
        self.toolButton_aktive_telefonate.setIconSize(QSize(32, 32))
        self.toolButton_aktive_telefonate.setCheckable(True)
        self.toolButton_aktive_telefonate.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_aktive_telefonate.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_aktive_telefonate)

        self.toolButton_anruf = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_anruf)
        self.toolButton_anruf.setObjectName(u"toolButton_anruf")
        sizePolicy.setHeightForWidth(self.toolButton_anruf.sizePolicy().hasHeightForWidth())
        self.toolButton_anruf.setSizePolicy(sizePolicy)
        icon3 = QIcon()
        icon3.addFile(u":/SF/call_log.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_anruf.setIcon(icon3)
        self.toolButton_anruf.setIconSize(QSize(32, 32))
        self.toolButton_anruf.setCheckable(True)
        self.toolButton_anruf.setChecked(True)
        self.toolButton_anruf.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_anruf.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_anruf)

        self.toolButton_chat = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_chat)
        self.toolButton_chat.setObjectName(u"toolButton_chat")
        sizePolicy.setHeightForWidth(self.toolButton_chat.sizePolicy().hasHeightForWidth())
        self.toolButton_chat.setSizePolicy(sizePolicy)
        icon4 = QIcon()
        icon4.addFile(u":/SF/chat.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_chat.setIcon(icon4)
        self.toolButton_chat.setIconSize(QSize(32, 32))
        self.toolButton_chat.setCheckable(True)
        self.toolButton_chat.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_chat.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_chat)

        self.toolButton_kontakte = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_kontakte)
        self.toolButton_kontakte.setObjectName(u"toolButton_kontakte")
        sizePolicy.setHeightForWidth(self.toolButton_kontakte.sizePolicy().hasHeightForWidth())
        self.toolButton_kontakte.setSizePolicy(sizePolicy)
        icon5 = QIcon()
        icon5.addFile(u":/SF/contacts.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_kontakte.setIcon(icon5)
        self.toolButton_kontakte.setIconSize(QSize(32, 32))
        self.toolButton_kontakte.setCheckable(True)
        self.toolButton_kontakte.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_kontakte.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_kontakte)

        self.toolButton_log = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_log)
        self.toolButton_log.setObjectName(u"toolButton_log")
        sizePolicy.setHeightForWidth(self.toolButton_log.sizePolicy().hasHeightForWidth())
        self.toolButton_log.setSizePolicy(sizePolicy)
        icon6 = QIcon()
        icon6.addFile(u":/SF/clarify.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_log.setIcon(icon6)
        self.toolButton_log.setIconSize(QSize(32, 32))
        self.toolButton_log.setCheckable(True)
        self.toolButton_log.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_log.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_log)

        self.toolButton_einstellungen = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_einstellungen)
        self.toolButton_einstellungen.setObjectName(u"toolButton_einstellungen")
        sizePolicy.setHeightForWidth(self.toolButton_einstellungen.sizePolicy().hasHeightForWidth())
        self.toolButton_einstellungen.setSizePolicy(sizePolicy)
        icon7 = QIcon()
        icon7.addFile(u":/SF/settings.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_einstellungen.setIcon(icon7)
        self.toolButton_einstellungen.setIconSize(QSize(32, 32))
        self.toolButton_einstellungen.setCheckable(True)
        self.toolButton_einstellungen.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_einstellungen.setAutoRaise(True)
        self.toolButton_einstellungen.setArrowType(Qt.ArrowType.NoArrow)

        self.verticalLayout.addWidget(self.toolButton_einstellungen)

        self.toolButton_about = BlinkToolButton(self.centralwidget)
        self.buttonGroup_hauptmenu.addButton(self.toolButton_about)
        self.toolButton_about.setObjectName(u"toolButton_about")
        sizePolicy.setHeightForWidth(self.toolButton_about.sizePolicy().hasHeightForWidth())
        self.toolButton_about.setSizePolicy(sizePolicy)
        self.toolButton_about.setIcon(icon)
        self.toolButton_about.setIconSize(QSize(32, 32))
        self.toolButton_about.setCheckable(True)
        self.toolButton_about.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.toolButton_about.setAutoRaise(True)

        self.verticalLayout.addWidget(self.toolButton_about)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)

        self.horizontalLayout_battery = QHBoxLayout()
        self.horizontalLayout_battery.setObjectName(u"horizontalLayout_battery")
        self.label_battery_headset = QLabel(self.centralwidget)
        self.label_battery_headset.setObjectName(u"label_battery_headset")
        self.label_battery_headset.setMaximumSize(QSize(24, 24))
        self.label_battery_headset.setPixmap(QPixmap(u":/SF/headphones_battery.svg"))
        self.label_battery_headset.setScaledContents(True)
        self.label_battery_headset.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_battery.addWidget(self.label_battery_headset)

        self.label_battery_charging = QLabel(self.centralwidget)
        self.label_battery_charging.setObjectName(u"label_battery_charging")
        self.label_battery_charging.setMaximumSize(QSize(24, 24))
        self.label_battery_charging.setPixmap(QPixmap(u":/SF/electric_bolt.svg"))
        self.label_battery_charging.setScaledContents(True)
        self.label_battery_charging.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_battery.addWidget(self.label_battery_charging)

        self.label_battery_alert = QLabel(self.centralwidget)
        self.label_battery_alert.setObjectName(u"label_battery_alert")
        self.label_battery_alert.setMaximumSize(QSize(24, 24))
        self.label_battery_alert.setPixmap(QPixmap(u":/SF/battery_alert.svg"))
        self.label_battery_alert.setScaledContents(True)
        self.label_battery_alert.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_battery.addWidget(self.label_battery_alert)


        self.verticalLayout.addLayout(self.horizontalLayout_battery)

        self.label_battery_percent = QLabel(self.centralwidget)
        self.label_battery_percent.setObjectName(u"label_battery_percent")
        self.label_battery_percent.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout.addWidget(self.label_battery_percent)


        self.horizontalLayout.addLayout(self.verticalLayout)

        self.verticalLayout_3 = QVBoxLayout()
        self.verticalLayout_3.setObjectName(u"verticalLayout_3")
        self.horizontalLayout_5 = QHBoxLayout()
        self.horizontalLayout_5.setObjectName(u"horizontalLayout_5")
        self.lineEdit_anruf = QLineEdit(self.centralwidget)
        self.lineEdit_anruf.setObjectName(u"lineEdit_anruf")
        self.lineEdit_anruf.setClearButtonEnabled(True)

        self.horizontalLayout_5.addWidget(self.lineEdit_anruf)

        self.toolButton_rufliste = QToolButton(self.centralwidget)
        self.toolButton_rufliste.setObjectName(u"toolButton_rufliste")
        icon8 = QIcon()
        icon8.addFile(u":/SF/phone_forward.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_rufliste.setIcon(icon8)
        self.toolButton_rufliste.setIconSize(QSize(32, 32))
        self.toolButton_rufliste.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.toolButton_rufliste.setArrowType(Qt.ArrowType.NoArrow)

        self.horizontalLayout_5.addWidget(self.toolButton_rufliste)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_5.addItem(self.horizontalSpacer_4)

        self.verticalLayout_15 = QVBoxLayout()
        self.verticalLayout_15.setObjectName(u"verticalLayout_15")
        self.label_anrufer = QLabel(self.centralwidget)
        self.label_anrufer.setObjectName(u"label_anrufer")

        self.verticalLayout_15.addWidget(self.label_anrufer)

        self.label_angerufener = QLabel(self.centralwidget)
        self.label_angerufener.setObjectName(u"label_angerufener")

        self.verticalLayout_15.addWidget(self.label_angerufener)


        self.horizontalLayout_5.addLayout(self.verticalLayout_15)

        self.toolButton_hoehrer_auflegen = QToolButton(self.centralwidget)
        self.toolButton_hoehrer_auflegen.setObjectName(u"toolButton_hoehrer_auflegen")
        self.toolButton_hoehrer_auflegen.setEnabled(False)
        icon9 = QIcon()
        icon9.addFile(u":/SF/call_end.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_hoehrer_auflegen.setIcon(icon9)
        self.toolButton_hoehrer_auflegen.setIconSize(QSize(32, 32))

        self.horizontalLayout_5.addWidget(self.toolButton_hoehrer_auflegen)

        self.toolButton_hoehrer_abnehmen = QToolButton(self.centralwidget)
        self.toolButton_hoehrer_abnehmen.setObjectName(u"toolButton_hoehrer_abnehmen")
        self.toolButton_hoehrer_abnehmen.setEnabled(False)
        icon10 = QIcon()
        icon10.addFile(u":/SF/call_green.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_hoehrer_abnehmen.setIcon(icon10)
        self.toolButton_hoehrer_abnehmen.setIconSize(QSize(32, 32))

        self.horizontalLayout_5.addWidget(self.toolButton_hoehrer_abnehmen)


        self.verticalLayout_3.addLayout(self.horizontalLayout_5)

        self.line = QFrame(self.centralwidget)
        self.line.setObjectName(u"line")
        self.line.setFrameShape(QFrame.Shape.HLine)
        self.line.setFrameShadow(QFrame.Shadow.Sunken)

        self.verticalLayout_3.addWidget(self.line)

        self.stackedWidget = AnimatedStackedWidget(self.centralwidget)
        self.stackedWidget.setObjectName(u"stackedWidget")
        self.stackedWidget.setFrameShape(QFrame.Shape.NoFrame)
        self.stackedWidget.setFrameShadow(QFrame.Shadow.Plain)
        self.stackedWidget.setLineWidth(0)
        self.page_avatar = QWidget()
        self.page_avatar.setObjectName(u"page_avatar")
        self.verticalLayout_6 = QVBoxLayout(self.page_avatar)
        self.verticalLayout_6.setObjectName(u"verticalLayout_6")
        self.formLayout = QFormLayout()
        self.formLayout.setObjectName(u"formLayout")
        self.formLayout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.formLayout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.label_2 = QLabel(self.page_avatar)
        self.label_2.setObjectName(u"label_2")

        self.formLayout.setWidget(0, QFormLayout.ItemRole.SpanningRole, self.label_2)

        self.checkBox_dnd = QCheckBox(self.page_avatar)
        self.checkBox_dnd.setObjectName(u"checkBox_dnd")

        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.checkBox_dnd)

        self.label_3 = QLabel(self.page_avatar)
        self.label_3.setObjectName(u"label_3")

        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.label_3)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.toolButton_verfuegbar = QToolButton(self.page_avatar)
        self.buttonGroup_chatverfuegbarkeit = QButtonGroup(LyperraClient)
        self.buttonGroup_chatverfuegbarkeit.setObjectName(u"buttonGroup_chatverfuegbarkeit")
        self.buttonGroup_chatverfuegbarkeit.addButton(self.toolButton_verfuegbar)
        self.toolButton_verfuegbar.setObjectName(u"toolButton_verfuegbar")
        self.toolButton_verfuegbar.setCheckable(True)
        self.toolButton_verfuegbar.setChecked(True)

        self.horizontalLayout_2.addWidget(self.toolButton_verfuegbar)

        self.toolButton_abwesend = QToolButton(self.page_avatar)
        self.buttonGroup_chatverfuegbarkeit.addButton(self.toolButton_abwesend)
        self.toolButton_abwesend.setObjectName(u"toolButton_abwesend")
        self.toolButton_abwesend.setCheckable(True)

        self.horizontalLayout_2.addWidget(self.toolButton_abwesend)

        self.toolButton_dnd = QToolButton(self.page_avatar)
        self.buttonGroup_chatverfuegbarkeit.addButton(self.toolButton_dnd)
        self.toolButton_dnd.setObjectName(u"toolButton_dnd")
        self.toolButton_dnd.setCheckable(True)

        self.horizontalLayout_2.addWidget(self.toolButton_dnd)

        self.lineEdit_abwesenheitsgrund = QLineEdit(self.page_avatar)
        self.lineEdit_abwesenheitsgrund.setObjectName(u"lineEdit_abwesenheitsgrund")
        self.lineEdit_abwesenheitsgrund.setClearButtonEnabled(True)

        self.horizontalLayout_2.addWidget(self.lineEdit_abwesenheitsgrund)

        self.horizontalLayout_2.setStretch(3, 1)

        self.formLayout.setLayout(3, QFormLayout.ItemRole.FieldRole, self.horizontalLayout_2)

        self.horizontalLayout_12 = QHBoxLayout()
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.horizontalSpacer_7 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_12.addItem(self.horizontalSpacer_7)

        self.lineEdit_chat_secretkey = QLineEdit(self.page_avatar)
        self.lineEdit_chat_secretkey.setObjectName(u"lineEdit_chat_secretkey")

        self.horizontalLayout_12.addWidget(self.lineEdit_chat_secretkey)

        self.pushButton_import_chat = QPushButton(self.page_avatar)
        self.pushButton_import_chat.setObjectName(u"pushButton_import_chat")

        self.horizontalLayout_12.addWidget(self.pushButton_import_chat)


        self.formLayout.setLayout(4, QFormLayout.ItemRole.FieldRole, self.horizontalLayout_12)

        self.horizontalLayout_9 = QHBoxLayout()
        self.horizontalLayout_9.setObjectName(u"horizontalLayout_9")
        self.label = QLabel(self.page_avatar)
        self.label.setObjectName(u"label")

        self.horizontalLayout_9.addWidget(self.label)

        self.comboBox_primaeres_telefon = QComboBox(self.page_avatar)
        self.comboBox_primaeres_telefon.setObjectName(u"comboBox_primaeres_telefon")

        self.horizontalLayout_9.addWidget(self.comboBox_primaeres_telefon)

        self.horizontalSpacer_5 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_9.addItem(self.horizontalSpacer_5)

        self.label_33 = QLabel(self.page_avatar)
        self.label_33.setObjectName(u"label_33")

        self.horizontalLayout_9.addWidget(self.label_33)

        self.lineEdit_aktuelle_nummer = QLineEdit(self.page_avatar)
        self.lineEdit_aktuelle_nummer.setObjectName(u"lineEdit_aktuelle_nummer")
        self.lineEdit_aktuelle_nummer.setReadOnly(True)

        self.horizontalLayout_9.addWidget(self.lineEdit_aktuelle_nummer)

        self.horizontalLayout_9.setStretch(1, 1)

        self.formLayout.setLayout(5, QFormLayout.ItemRole.FieldRole, self.horizontalLayout_9)

        self.label_10 = QLabel(self.page_avatar)
        self.label_10.setObjectName(u"label_10")

        self.formLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.label_10)

        self.listWidget_gruppen = QListWidget(self.page_avatar)
        self.listWidget_gruppen.setObjectName(u"listWidget_gruppen")
        self.listWidget_gruppen.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.formLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.listWidget_gruppen)

        self.label_13 = QLabel(self.page_avatar)
        self.label_13.setObjectName(u"label_13")

        self.formLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.label_13)

        self.listWidget_umleitungen = QListWidget(self.page_avatar)
        self.listWidget_umleitungen.setObjectName(u"listWidget_umleitungen")
        self.listWidget_umleitungen.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.formLayout.setWidget(8, QFormLayout.ItemRole.SpanningRole, self.listWidget_umleitungen)


        self.verticalLayout_6.addLayout(self.formLayout)

        self.verticalSpacer_3 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_6.addItem(self.verticalSpacer_3)

        self.stackedWidget.addWidget(self.page_avatar)
        self.page_aktive_telefonate = QWidget()
        self.page_aktive_telefonate.setObjectName(u"page_aktive_telefonate")
        self.verticalLayout_16 = QVBoxLayout(self.page_aktive_telefonate)
        self.verticalLayout_16.setObjectName(u"verticalLayout_16")
        self.scrollArea_aktive_telefonate = GenericContainerWidget(self.page_aktive_telefonate)
        self.scrollArea_aktive_telefonate.setObjectName(u"scrollArea_aktive_telefonate")
        self.scrollArea_aktive_telefonate.setWidgetResizable(True)
        self.scrollAreaWidgetContents_aktive_telefonate = QWidget()
        self.scrollAreaWidgetContents_aktive_telefonate.setObjectName(u"scrollAreaWidgetContents_aktive_telefonate")
        self.scrollAreaWidgetContents_aktive_telefonate.setGeometry(QRect(0, 0, 96, 26))
        self.verticalLayout_18 = QVBoxLayout(self.scrollAreaWidgetContents_aktive_telefonate)
        self.verticalLayout_18.setSpacing(6)
        self.verticalLayout_18.setObjectName(u"verticalLayout_18")
        self.verticalLayout_18.setContentsMargins(0, 0, 0, 0)
        self.verticalSpacer_4 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_18.addItem(self.verticalSpacer_4)

        self.scrollArea_aktive_telefonate.setWidget(self.scrollAreaWidgetContents_aktive_telefonate)

        self.verticalLayout_16.addWidget(self.scrollArea_aktive_telefonate)

        self.stackedWidget.addWidget(self.page_aktive_telefonate)
        self.page_anrufe = QWidget()
        self.page_anrufe.setObjectName(u"page_anrufe")
        self.verticalLayout_12 = QVBoxLayout(self.page_anrufe)
        self.verticalLayout_12.setObjectName(u"verticalLayout_12")
        self.splitter_anrufe = QSplitter(self.page_anrufe)
        self.splitter_anrufe.setObjectName(u"splitter_anrufe")
        self.splitter_anrufe.setOrientation(Qt.Orientation.Horizontal)
        self.splitter_favoriten = QSplitter(self.splitter_anrufe)
        self.splitter_favoriten.setObjectName(u"splitter_favoriten")
        self.splitter_favoriten.setOrientation(Qt.Orientation.Vertical)
        self.layoutWidget = QWidget(self.splitter_favoriten)
        self.layoutWidget.setObjectName(u"layoutWidget")
        self.verticalLayout_9 = QVBoxLayout(self.layoutWidget)
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.verticalLayout_9.setContentsMargins(0, 0, 0, 0)
        self.label_11 = QLabel(self.layoutWidget)
        self.label_11.setObjectName(u"label_11")
        self.label_11.setStyleSheet(u"font-weight: bold;")

        self.verticalLayout_9.addWidget(self.label_11)

        self.scrollArea_favoriten_anrufe = GenericContainerWidget(self.layoutWidget)
        self.scrollArea_favoriten_anrufe.setObjectName(u"scrollArea_favoriten_anrufe")
        self.scrollArea_favoriten_anrufe.setWidgetResizable(True)
        self.scrollAreaWidgetContents_favoriten_anrufe = QWidget()
        self.scrollAreaWidgetContents_favoriten_anrufe.setObjectName(u"scrollAreaWidgetContents_favoriten_anrufe")
        self.scrollAreaWidgetContents_favoriten_anrufe.setGeometry(QRect(0, 0, 96, 26))
        self.verticalLayout_19 = QVBoxLayout(self.scrollAreaWidgetContents_favoriten_anrufe)
        self.verticalLayout_19.setObjectName(u"verticalLayout_19")
        self.verticalSpacer_6 = QSpacerItem(20, 250, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_19.addItem(self.verticalSpacer_6)

        self.scrollArea_favoriten_anrufe.setWidget(self.scrollAreaWidgetContents_favoriten_anrufe)

        self.verticalLayout_9.addWidget(self.scrollArea_favoriten_anrufe)

        self.splitter_favoriten.addWidget(self.layoutWidget)
        self.layoutWidget1 = QWidget(self.splitter_favoriten)
        self.layoutWidget1.setObjectName(u"layoutWidget1")
        self.verticalLayout_11 = QVBoxLayout(self.layoutWidget1)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.verticalLayout_11.setContentsMargins(0, 0, 0, 0)
        self.label_12 = QLabel(self.layoutWidget1)
        self.label_12.setObjectName(u"label_12")
        self.label_12.setStyleSheet(u"font-weight: bold;")

        self.verticalLayout_11.addWidget(self.label_12)

        self.scrollArea_favoriten_funktionstasten = GenericContainerWidget(self.layoutWidget1)
        self.scrollArea_favoriten_funktionstasten.setObjectName(u"scrollArea_favoriten_funktionstasten")
        self.scrollArea_favoriten_funktionstasten.setWidgetResizable(True)
        self.scrollAreaWidgetContents_favoriten_funktionstasten = QWidget()
        self.scrollAreaWidgetContents_favoriten_funktionstasten.setObjectName(u"scrollAreaWidgetContents_favoriten_funktionstasten")
        self.scrollAreaWidgetContents_favoriten_funktionstasten.setGeometry(QRect(0, 0, 96, 26))
        self.verticalLayout_20 = QVBoxLayout(self.scrollAreaWidgetContents_favoriten_funktionstasten)
        self.verticalLayout_20.setObjectName(u"verticalLayout_20")
        self.verticalSpacer_7 = QSpacerItem(20, 249, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_20.addItem(self.verticalSpacer_7)

        self.scrollArea_favoriten_funktionstasten.setWidget(self.scrollAreaWidgetContents_favoriten_funktionstasten)

        self.verticalLayout_11.addWidget(self.scrollArea_favoriten_funktionstasten)

        self.splitter_favoriten.addWidget(self.layoutWidget1)
        self.splitter_anrufe.addWidget(self.splitter_favoriten)
        self.gridLayoutWidget = QWidget(self.splitter_anrufe)
        self.gridLayoutWidget.setObjectName(u"gridLayoutWidget")
        self.gridLayout_3 = QGridLayout(self.gridLayoutWidget)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.gridLayout_3.setContentsMargins(0, 0, 0, 0)
        self.comboBox_rufliste_anrufe = QComboBox(self.gridLayoutWidget)
        self.comboBox_rufliste_anrufe.addItem("")
        self.comboBox_rufliste_anrufe.addItem("")
        self.comboBox_rufliste_anrufe.addItem("")
        self.comboBox_rufliste_anrufe.addItem("")
        self.comboBox_rufliste_anrufe.addItem("")
        self.comboBox_rufliste_anrufe.setObjectName(u"comboBox_rufliste_anrufe")

        self.gridLayout_3.addWidget(self.comboBox_rufliste_anrufe, 2, 1, 1, 1)

        self.comboBox_rufliste_gruppe = QComboBox(self.gridLayoutWidget)
        self.comboBox_rufliste_gruppe.addItem("")
        self.comboBox_rufliste_gruppe.setObjectName(u"comboBox_rufliste_gruppe")

        self.gridLayout_3.addWidget(self.comboBox_rufliste_gruppe, 2, 3, 1, 1)

        self.label_9 = QLabel(self.gridLayoutWidget)
        self.label_9.setObjectName(u"label_9")
        self.label_9.setStyleSheet(u"font-weight: bold;")

        self.gridLayout_3.addWidget(self.label_9, 0, 0, 1, 2)

        self.label_6 = QLabel(self.gridLayoutWidget)
        self.label_6.setObjectName(u"label_6")

        self.gridLayout_3.addWidget(self.label_6, 1, 1, 1, 1)

        self.tableView_anrufe = QTableView(self.gridLayoutWidget)
        self.tableView_anrufe.setObjectName(u"tableView_anrufe")
        self.tableView_anrufe.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tableView_anrufe.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tableView_anrufe.horizontalHeader().setStretchLastSection(True)

        self.gridLayout_3.addWidget(self.tableView_anrufe, 3, 0, 1, 4)

        self.label_8 = QLabel(self.gridLayoutWidget)
        self.label_8.setObjectName(u"label_8")

        self.gridLayout_3.addWidget(self.label_8, 1, 3, 1, 1)

        self.label_5 = QLabel(self.gridLayoutWidget)
        self.label_5.setObjectName(u"label_5")

        self.gridLayout_3.addWidget(self.label_5, 1, 0, 1, 1)

        self.comboBox_rufliste_sortieren = QComboBox(self.gridLayoutWidget)
        self.comboBox_rufliste_sortieren.addItem("")
        self.comboBox_rufliste_sortieren.addItem("")
        self.comboBox_rufliste_sortieren.setObjectName(u"comboBox_rufliste_sortieren")

        self.gridLayout_3.addWidget(self.comboBox_rufliste_sortieren, 2, 0, 1, 1)

        self.comboBox_rufliste_zeitraum = QComboBox(self.gridLayoutWidget)
        self.comboBox_rufliste_zeitraum.addItem("")
        self.comboBox_rufliste_zeitraum.addItem("")
        self.comboBox_rufliste_zeitraum.addItem("")
        self.comboBox_rufliste_zeitraum.addItem("")
        self.comboBox_rufliste_zeitraum.setObjectName(u"comboBox_rufliste_zeitraum")

        self.gridLayout_3.addWidget(self.comboBox_rufliste_zeitraum, 2, 2, 1, 1)

        self.horizontalLayout_15 = QHBoxLayout()
        self.horizontalLayout_15.setObjectName(u"horizontalLayout_15")
        self.horizontalSpacer_8 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_15.addItem(self.horizontalSpacer_8)

        self.toolButton_rueckruf = QToolButton(self.gridLayoutWidget)
        self.toolButton_rueckruf.setObjectName(u"toolButton_rueckruf")
        self.toolButton_rueckruf.setEnabled(False)
        self.toolButton_rueckruf.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        icon11 = QIcon()
        icon11.addFile(u":/SF/call.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_rueckruf.setIcon(icon11)
        self.toolButton_rueckruf.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.horizontalLayout_15.addWidget(self.toolButton_rueckruf)

        self.toolButton_add_to_contacts = QToolButton(self.gridLayoutWidget)
        self.toolButton_add_to_contacts.setObjectName(u"toolButton_add_to_contacts")
        self.toolButton_add_to_contacts.setEnabled(False)
        self.toolButton_add_to_contacts.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.toolButton_add_to_contacts.setIcon(icon5)
        self.toolButton_add_to_contacts.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.horizontalLayout_15.addWidget(self.toolButton_add_to_contacts)


        self.gridLayout_3.addLayout(self.horizontalLayout_15, 0, 2, 1, 2)

        self.label_7 = QLabel(self.gridLayoutWidget)
        self.label_7.setObjectName(u"label_7")

        self.gridLayout_3.addWidget(self.label_7, 1, 2, 1, 1)

        self.splitter_anrufe.addWidget(self.gridLayoutWidget)

        self.verticalLayout_12.addWidget(self.splitter_anrufe)

        self.stackedWidget.addWidget(self.page_anrufe)
        self.page_chat = QWidget()
        self.page_chat.setObjectName(u"page_chat")
        self.verticalLayout_10 = QVBoxLayout(self.page_chat)
        self.verticalLayout_10.setObjectName(u"verticalLayout_10")
        self.splitter_chat = QSplitter(self.page_chat)
        self.splitter_chat.setObjectName(u"splitter_chat")
        self.splitter_chat.setOrientation(Qt.Orientation.Horizontal)
        self.layoutWidget2 = QWidget(self.splitter_chat)
        self.layoutWidget2.setObjectName(u"layoutWidget2")
        self.verticalLayout_2 = QVBoxLayout(self.layoutWidget2)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_8 = QHBoxLayout()
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.comboBox_kollegenliste = QComboBox(self.layoutWidget2)
        self.comboBox_kollegenliste.setObjectName(u"comboBox_kollegenliste")

        self.horizontalLayout_8.addWidget(self.comboBox_kollegenliste)

        self.toolButton_chat_hinzu = QToolButton(self.layoutWidget2)
        self.toolButton_chat_hinzu.setObjectName(u"toolButton_chat_hinzu")
        icon12 = QIcon(QIcon.fromTheme(u"list-add"))
        self.toolButton_chat_hinzu.setIcon(icon12)

        self.horizontalLayout_8.addWidget(self.toolButton_chat_hinzu)


        self.verticalLayout_2.addLayout(self.horizontalLayout_8)

        self.container_favoriten_chat = GenericContainerWidget(self.layoutWidget2)
        self.container_favoriten_chat.setObjectName(u"container_favoriten_chat")
        self.container_favoriten_chat.setWidgetResizable(True)
        self.scrollArea_favoriten_chat_child = QWidget()
        self.scrollArea_favoriten_chat_child.setObjectName(u"scrollArea_favoriten_chat_child")
        self.scrollArea_favoriten_chat_child.setGeometry(QRect(0, 0, 96, 26))
        self.verticalLayout_17 = QVBoxLayout(self.scrollArea_favoriten_chat_child)
        self.verticalLayout_17.setObjectName(u"verticalLayout_17")
        self.verticalSpacer_5 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_17.addItem(self.verticalSpacer_5)

        self.container_favoriten_chat.setWidget(self.scrollArea_favoriten_chat_child)

        self.verticalLayout_2.addWidget(self.container_favoriten_chat)

        self.splitter_chat.addWidget(self.layoutWidget2)
        self.layoutWidget3 = QWidget(self.splitter_chat)
        self.layoutWidget3.setObjectName(u"layoutWidget3")
        self.verticalLayout_7 = QVBoxLayout(self.layoutWidget3)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.verticalLayout_7.setContentsMargins(0, 0, 0, 0)
        self.listView_chat = QListView(self.layoutWidget3)
        self.listView_chat.setObjectName(u"listView_chat")

        self.verticalLayout_7.addWidget(self.listView_chat)

        self.lineEdit_chat = QLineEdit(self.layoutWidget3)
        self.lineEdit_chat.setObjectName(u"lineEdit_chat")
        self.lineEdit_chat.setEnabled(False)

        self.verticalLayout_7.addWidget(self.lineEdit_chat)

        self.splitter_chat.addWidget(self.layoutWidget3)

        self.verticalLayout_10.addWidget(self.splitter_chat)

        self.stackedWidget.addWidget(self.page_chat)
        self.page_kontakte = QWidget()
        self.page_kontakte.setObjectName(u"page_kontakte")
        self.verticalLayout_14 = QVBoxLayout(self.page_kontakte)
        self.verticalLayout_14.setObjectName(u"verticalLayout_14")
        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.pushButton_kontakte_alle = QPushButton(self.page_kontakte)
        self.buttonGroup_kontakte = QButtonGroup(LyperraClient)
        self.buttonGroup_kontakte.setObjectName(u"buttonGroup_kontakte")
        self.buttonGroup_kontakte.addButton(self.pushButton_kontakte_alle)
        self.pushButton_kontakte_alle.setObjectName(u"pushButton_kontakte_alle")
        self.pushButton_kontakte_alle.setStyleSheet(u"QPushButton {\n"
"        border-radius: 6px;\n"
"        padding: 10px 16px;\n"
"    }\n"
"    QPushButton:checked {\n"
"        background-color: #F59C00;\n"
"    }")
        self.pushButton_kontakte_alle.setCheckable(True)
        self.pushButton_kontakte_alle.setChecked(True)

        self.horizontalLayout_4.addWidget(self.pushButton_kontakte_alle)

        self.pushButton_kontakte_oeffentlich = QPushButton(self.page_kontakte)
        self.buttonGroup_kontakte.addButton(self.pushButton_kontakte_oeffentlich)
        self.pushButton_kontakte_oeffentlich.setObjectName(u"pushButton_kontakte_oeffentlich")
        self.pushButton_kontakte_oeffentlich.setStyleSheet(u"QPushButton {\n"
"        border-radius: 6px;\n"
"        padding: 10px 16px;\n"
"    }\n"
"    QPushButton:checked {\n"
"        background-color: #F59C00;\n"
"    }")
        self.pushButton_kontakte_oeffentlich.setCheckable(True)

        self.horizontalLayout_4.addWidget(self.pushButton_kontakte_oeffentlich)

        self.pushButton_kontakte_benutzer = QPushButton(self.page_kontakte)
        self.buttonGroup_kontakte.addButton(self.pushButton_kontakte_benutzer)
        self.pushButton_kontakte_benutzer.setObjectName(u"pushButton_kontakte_benutzer")
        self.pushButton_kontakte_benutzer.setStyleSheet(u"QPushButton {\n"
"        border-radius: 6px;\n"
"        padding: 10px 16px;\n"
"    }\n"
"    QPushButton:checked {\n"
"        background-color: #F59C00;\n"
"    }")
        self.pushButton_kontakte_benutzer.setCheckable(True)

        self.horizontalLayout_4.addWidget(self.pushButton_kontakte_benutzer)

        self.pushButton_kontakte_privat = QPushButton(self.page_kontakte)
        self.buttonGroup_kontakte.addButton(self.pushButton_kontakte_privat)
        self.pushButton_kontakte_privat.setObjectName(u"pushButton_kontakte_privat")
        self.pushButton_kontakte_privat.setStyleSheet(u"QPushButton {\n"
"        border-radius: 6px;\n"
"        padding: 10px 16px;\n"
"    }\n"
"    QPushButton:checked {\n"
"        background-color: #F59C00;\n"
"    }")
        self.pushButton_kontakte_privat.setCheckable(True)

        self.horizontalLayout_4.addWidget(self.pushButton_kontakte_privat)

        self.lineEdit_kontakte_suche = DelayedLineEdit(self.page_kontakte)
        self.lineEdit_kontakte_suche.setObjectName(u"lineEdit_kontakte_suche")
        self.lineEdit_kontakte_suche.setClearButtonEnabled(True)

        self.horizontalLayout_4.addWidget(self.lineEdit_kontakte_suche)


        self.verticalLayout_14.addLayout(self.horizontalLayout_4)

        self.splitter_kontakte = QSplitter(self.page_kontakte)
        self.splitter_kontakte.setObjectName(u"splitter_kontakte")
        self.splitter_kontakte.setOrientation(Qt.Orientation.Horizontal)
        self.tableView_kontakte = HoverTrackingTableView(self.splitter_kontakte)
        self.tableView_kontakte.setObjectName(u"tableView_kontakte")
        self.tableView_kontakte.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tableView_kontakte.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.splitter_kontakte.addWidget(self.tableView_kontakte)
        self.tableView_kontakte.horizontalHeader().setStretchLastSection(True)
        self.verticalLayoutWidget = QWidget(self.splitter_kontakte)
        self.verticalLayoutWidget.setObjectName(u"verticalLayoutWidget")
        self.verticalLayout_13 = QVBoxLayout(self.verticalLayoutWidget)
        self.verticalLayout_13.setObjectName(u"verticalLayout_13")
        self.verticalLayout_13.setContentsMargins(0, 0, 0, 0)
        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_3.addItem(self.horizontalSpacer_2)

        self.toolButton_kontakt_del = QToolButton(self.verticalLayoutWidget)
        self.toolButton_kontakt_del.setObjectName(u"toolButton_kontakt_del")
        self.toolButton_kontakt_del.setEnabled(False)
        icon13 = QIcon()
        icon13.addFile(u":/SF/person_remove.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_kontakt_del.setIcon(icon13)

        self.horizontalLayout_3.addWidget(self.toolButton_kontakt_del)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_3.addItem(self.horizontalSpacer)

        self.toolButton_kontakt_add = QToolButton(self.verticalLayoutWidget)
        self.toolButton_kontakt_add.setObjectName(u"toolButton_kontakt_add")
        icon14 = QIcon()
        icon14.addFile(u":/SF/person_add.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_kontakt_add.setIcon(icon14)

        self.horizontalLayout_3.addWidget(self.toolButton_kontakt_add)


        self.verticalLayout_13.addLayout(self.horizontalLayout_3)

        self.scrollArea = QScrollArea(self.verticalLayoutWidget)
        self.scrollArea.setObjectName(u"scrollArea")
        self.scrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents = QWidget()
        self.scrollAreaWidgetContents.setObjectName(u"scrollAreaWidgetContents")
        self.scrollAreaWidgetContents.setGeometry(QRect(0, 0, 184, 602))
        self.formLayout_2 = QFormLayout(self.scrollAreaWidgetContents)
        self.formLayout_2.setObjectName(u"formLayout_2")
        self.label_14 = QLabel(self.scrollAreaWidgetContents)
        self.label_14.setObjectName(u"label_14")
        self.label_14.setStyleSheet(u"font-weight: bold;")

        self.formLayout_2.setWidget(0, QFormLayout.ItemRole.LabelRole, self.label_14)

        self.label_15 = QLabel(self.scrollAreaWidgetContents)
        self.label_15.setObjectName(u"label_15")

        self.formLayout_2.setWidget(1, QFormLayout.ItemRole.LabelRole, self.label_15)

        self.lineEdit_kontakt_vorname = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_vorname.setObjectName(u"lineEdit_kontakt_vorname")
        self.lineEdit_kontakt_vorname.setEnabled(False)

        self.formLayout_2.setWidget(1, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_vorname)

        self.label_16 = QLabel(self.scrollAreaWidgetContents)
        self.label_16.setObjectName(u"label_16")

        self.formLayout_2.setWidget(2, QFormLayout.ItemRole.LabelRole, self.label_16)

        self.lineEdit_kontakt_nachname = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_nachname.setObjectName(u"lineEdit_kontakt_nachname")
        self.lineEdit_kontakt_nachname.setEnabled(False)

        self.formLayout_2.setWidget(2, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_nachname)

        self.label_17 = QLabel(self.scrollAreaWidgetContents)
        self.label_17.setObjectName(u"label_17")

        self.formLayout_2.setWidget(3, QFormLayout.ItemRole.LabelRole, self.label_17)

        self.lineEdit_kontakt_firma = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_firma.setObjectName(u"lineEdit_kontakt_firma")
        self.lineEdit_kontakt_firma.setEnabled(False)

        self.formLayout_2.setWidget(3, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_firma)

        self.label_18 = QLabel(self.scrollAreaWidgetContents)
        self.label_18.setObjectName(u"label_18")
        self.label_18.setStyleSheet(u"font-weight: bold;")

        self.formLayout_2.setWidget(4, QFormLayout.ItemRole.LabelRole, self.label_18)

        self.label_19 = QLabel(self.scrollAreaWidgetContents)
        self.label_19.setObjectName(u"label_19")

        self.formLayout_2.setWidget(5, QFormLayout.ItemRole.LabelRole, self.label_19)

        self.lineEdit_kontakt_strasse = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_strasse.setObjectName(u"lineEdit_kontakt_strasse")
        self.lineEdit_kontakt_strasse.setEnabled(False)

        self.formLayout_2.setWidget(5, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_strasse)

        self.label_20 = QLabel(self.scrollAreaWidgetContents)
        self.label_20.setObjectName(u"label_20")

        self.formLayout_2.setWidget(6, QFormLayout.ItemRole.LabelRole, self.label_20)

        self.lineEdit_kontakt_plz = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_plz.setObjectName(u"lineEdit_kontakt_plz")
        self.lineEdit_kontakt_plz.setEnabled(False)

        self.formLayout_2.setWidget(6, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_plz)

        self.label_21 = QLabel(self.scrollAreaWidgetContents)
        self.label_21.setObjectName(u"label_21")

        self.formLayout_2.setWidget(7, QFormLayout.ItemRole.LabelRole, self.label_21)

        self.lineEdit_kontakt_stadt = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_stadt.setObjectName(u"lineEdit_kontakt_stadt")
        self.lineEdit_kontakt_stadt.setEnabled(False)

        self.formLayout_2.setWidget(7, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_stadt)

        self.label_22 = QLabel(self.scrollAreaWidgetContents)
        self.label_22.setObjectName(u"label_22")

        self.formLayout_2.setWidget(8, QFormLayout.ItemRole.LabelRole, self.label_22)

        self.lineEdit_kontakt_bundesland = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_bundesland.setObjectName(u"lineEdit_kontakt_bundesland")
        self.lineEdit_kontakt_bundesland.setEnabled(False)

        self.formLayout_2.setWidget(8, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_bundesland)

        self.label_23 = QLabel(self.scrollAreaWidgetContents)
        self.label_23.setObjectName(u"label_23")
        self.label_23.setStyleSheet(u"font-weight: bold;")

        self.formLayout_2.setWidget(9, QFormLayout.ItemRole.LabelRole, self.label_23)

        self.toolButton_kontakt_rufnummer = LToolButton(self.scrollAreaWidgetContents)
        self.toolButton_kontakt_rufnummer.setObjectName(u"toolButton_kontakt_rufnummer")

        self.formLayout_2.setWidget(10, QFormLayout.ItemRole.LabelRole, self.toolButton_kontakt_rufnummer)

        self.lineEdit_kontakt_rufnummer = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_rufnummer.setObjectName(u"lineEdit_kontakt_rufnummer")
        self.lineEdit_kontakt_rufnummer.setEnabled(False)

        self.formLayout_2.setWidget(10, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_rufnummer)

        self.toolButton_kontakt_nummer_privat = LToolButton(self.scrollAreaWidgetContents)
        self.toolButton_kontakt_nummer_privat.setObjectName(u"toolButton_kontakt_nummer_privat")

        self.formLayout_2.setWidget(11, QFormLayout.ItemRole.LabelRole, self.toolButton_kontakt_nummer_privat)

        self.lineEdit_kontakt_nummer_privat = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_nummer_privat.setObjectName(u"lineEdit_kontakt_nummer_privat")
        self.lineEdit_kontakt_nummer_privat.setEnabled(False)

        self.formLayout_2.setWidget(11, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_nummer_privat)

        self.toolButton_kontakt_nummer_mobil = LToolButton(self.scrollAreaWidgetContents)
        self.toolButton_kontakt_nummer_mobil.setObjectName(u"toolButton_kontakt_nummer_mobil")

        self.formLayout_2.setWidget(12, QFormLayout.ItemRole.LabelRole, self.toolButton_kontakt_nummer_mobil)

        self.lineEdit_kontakt_nummer_mobil = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_nummer_mobil.setObjectName(u"lineEdit_kontakt_nummer_mobil")
        self.lineEdit_kontakt_nummer_mobil.setEnabled(False)

        self.formLayout_2.setWidget(12, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_nummer_mobil)

        self.label_27 = QLabel(self.scrollAreaWidgetContents)
        self.label_27.setObjectName(u"label_27")

        self.formLayout_2.setWidget(13, QFormLayout.ItemRole.LabelRole, self.label_27)

        self.lineEdit_kontakt_nummer_fax = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_nummer_fax.setObjectName(u"lineEdit_kontakt_nummer_fax")
        self.lineEdit_kontakt_nummer_fax.setEnabled(False)

        self.formLayout_2.setWidget(13, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_nummer_fax)

        self.label_28 = QLabel(self.scrollAreaWidgetContents)
        self.label_28.setObjectName(u"label_28")
        self.label_28.setStyleSheet(u"font-weight: bold;")

        self.formLayout_2.setWidget(14, QFormLayout.ItemRole.LabelRole, self.label_28)

        self.toolButton_kontakt_email = LToolButton(self.scrollAreaWidgetContents)
        self.toolButton_kontakt_email.setObjectName(u"toolButton_kontakt_email")

        self.formLayout_2.setWidget(15, QFormLayout.ItemRole.LabelRole, self.toolButton_kontakt_email)

        self.lineEdit_kontakt_email = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_email.setObjectName(u"lineEdit_kontakt_email")
        self.lineEdit_kontakt_email.setEnabled(False)

        self.formLayout_2.setWidget(15, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_email)

        self.toolButton_kontakt_url = LToolButton(self.scrollAreaWidgetContents)
        self.toolButton_kontakt_url.setObjectName(u"toolButton_kontakt_url")

        self.formLayout_2.setWidget(16, QFormLayout.ItemRole.LabelRole, self.toolButton_kontakt_url)

        self.lineEdit_kontakt_url = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_url.setObjectName(u"lineEdit_kontakt_url")
        self.lineEdit_kontakt_url.setEnabled(False)

        self.formLayout_2.setWidget(16, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_url)

        self.label_31 = QLabel(self.scrollAreaWidgetContents)
        self.label_31.setObjectName(u"label_31")
        self.label_31.setStyleSheet(u"font-weight: bold;")

        self.formLayout_2.setWidget(17, QFormLayout.ItemRole.LabelRole, self.label_31)

        self.label_32 = QLabel(self.scrollAreaWidgetContents)
        self.label_32.setObjectName(u"label_32")

        self.formLayout_2.setWidget(18, QFormLayout.ItemRole.LabelRole, self.label_32)

        self.lineEdit_kontakt_kommentar = QLineEdit(self.scrollAreaWidgetContents)
        self.lineEdit_kontakt_kommentar.setObjectName(u"lineEdit_kontakt_kommentar")
        self.lineEdit_kontakt_kommentar.setEnabled(False)

        self.formLayout_2.setWidget(18, QFormLayout.ItemRole.FieldRole, self.lineEdit_kontakt_kommentar)

        self.buttonBox_kontakt = QDialogButtonBox(self.scrollAreaWidgetContents)
        self.buttonBox_kontakt.setObjectName(u"buttonBox_kontakt")
        self.buttonBox_kontakt.setEnabled(False)
        self.buttonBox_kontakt.setStandardButtons(QDialogButtonBox.StandardButton.Save)

        self.formLayout_2.setWidget(19, QFormLayout.ItemRole.FieldRole, self.buttonBox_kontakt)

        self.scrollArea.setWidget(self.scrollAreaWidgetContents)

        self.verticalLayout_13.addWidget(self.scrollArea)

        self.splitter_kontakte.addWidget(self.verticalLayoutWidget)

        self.verticalLayout_14.addWidget(self.splitter_kontakte)

        self.verticalLayout_14.setStretch(1, 1)
        self.stackedWidget.addWidget(self.page_kontakte)
        self.page_log = QWidget()
        self.page_log.setObjectName(u"page_log")
        self.verticalLayout_8 = QVBoxLayout(self.page_log)
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.textEdit_log = QTextEdit(self.page_log)
        self.textEdit_log.setObjectName(u"textEdit_log")
        self.textEdit_log.setReadOnly(True)
        self.textEdit_log.setTabStopDistance(40.000000000000000)

        self.verticalLayout_8.addWidget(self.textEdit_log)

        self.horizontalLayout_11 = QHBoxLayout()
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_11.addItem(self.horizontalSpacer_3)

        self.pushButton_log_trenner = QPushButton(self.page_log)
        self.pushButton_log_trenner.setObjectName(u"pushButton_log_trenner")
        icon15 = QIcon(QIcon.fromTheme(u"format-indent-more"))
        self.pushButton_log_trenner.setIcon(icon15)

        self.horizontalLayout_11.addWidget(self.pushButton_log_trenner)

        self.pushButton_log_clear = QPushButton(self.page_log)
        self.pushButton_log_clear.setObjectName(u"pushButton_log_clear")
        icon16 = QIcon()
        icon16.addFile(u":/SF/delete.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.pushButton_log_clear.setIcon(icon16)

        self.horizontalLayout_11.addWidget(self.pushButton_log_clear)


        self.verticalLayout_8.addLayout(self.horizontalLayout_11)

        self.stackedWidget.addWidget(self.page_log)
        self.page_einstellungen = QWidget()
        self.page_einstellungen.setObjectName(u"page_einstellungen")
        self.verticalLayout_5 = QVBoxLayout(self.page_einstellungen)
        self.verticalLayout_5.setSpacing(20)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_4 = QVBoxLayout()
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.label_4 = QLabel(self.page_einstellungen)
        self.label_4.setObjectName(u"label_4")
        self.label_4.setStyleSheet(u"font-weight: bold;")

        self.verticalLayout_4.addWidget(self.label_4)

        self.horizontalLayout_6 = QHBoxLayout()
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.toolButton_avatar = AvatarToolButton(self.page_einstellungen)
        self.toolButton_avatar.setObjectName(u"toolButton_avatar")
        self.toolButton_avatar.setIcon(icon1)
        self.toolButton_avatar.setIconSize(QSize(64, 64))

        self.horizontalLayout_6.addWidget(self.toolButton_avatar)


        self.verticalLayout_4.addLayout(self.horizontalLayout_6)

        self.horizontalLayout_7 = QHBoxLayout()
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.pushButton_avatar_loeschen = QPushButton(self.page_einstellungen)
        self.pushButton_avatar_loeschen.setObjectName(u"pushButton_avatar_loeschen")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.pushButton_avatar_loeschen.sizePolicy().hasHeightForWidth())
        self.pushButton_avatar_loeschen.setSizePolicy(sizePolicy1)
        self.pushButton_avatar_loeschen.setIcon(icon16)
        self.pushButton_avatar_loeschen.setIconSize(QSize(16, 16))

        self.horizontalLayout_7.addWidget(self.pushButton_avatar_loeschen)


        self.verticalLayout_4.addLayout(self.horizontalLayout_7)


        self.verticalLayout_5.addLayout(self.verticalLayout_4)

        self.gridLayout_2 = QGridLayout()
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.label_vorname = QLabel(self.page_einstellungen)
        self.label_vorname.setObjectName(u"label_vorname")
        self.label_vorname.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_2.addWidget(self.label_vorname, 1, 0, 1, 1)

        self.label_nachname = QLabel(self.page_einstellungen)
        self.label_nachname.setObjectName(u"label_nachname")
        self.label_nachname.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_2.addWidget(self.label_nachname, 1, 2, 1, 1)

        self.label_profil = QLabel(self.page_einstellungen)
        self.label_profil.setObjectName(u"label_profil")
        self.label_profil.setStyleSheet(u"font-weight: bold;")
        self.label_profil.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_2.addWidget(self.label_profil, 0, 0, 1, 4)

        self.lineEdit_vorname = QLineEdit(self.page_einstellungen)
        self.lineEdit_vorname.setObjectName(u"lineEdit_vorname")
        self.lineEdit_vorname.setEnabled(False)

        self.gridLayout_2.addWidget(self.lineEdit_vorname, 1, 1, 1, 1)

        self.lineEdit_nachname = QLineEdit(self.page_einstellungen)
        self.lineEdit_nachname.setObjectName(u"lineEdit_nachname")
        self.lineEdit_nachname.setEnabled(False)

        self.gridLayout_2.addWidget(self.lineEdit_nachname, 1, 3, 1, 1)


        self.verticalLayout_5.addLayout(self.gridLayout_2)

        self.gridLayout = QGridLayout()
        self.gridLayout.setObjectName(u"gridLayout")
        self.lineEdit_loginid = QLineEdit(self.page_einstellungen)
        self.lineEdit_loginid.setObjectName(u"lineEdit_loginid")
        self.lineEdit_loginid.setClearButtonEnabled(True)

        self.gridLayout.addWidget(self.lineEdit_loginid, 2, 1, 1, 1)

        self.checkBox_passwort_speichern = QCheckBox(self.page_einstellungen)
        self.checkBox_passwort_speichern.setObjectName(u"checkBox_passwort_speichern")

        self.gridLayout.addWidget(self.checkBox_passwort_speichern, 3, 1, 1, 1)

        self.checkBox_softphone_verwenden = QCheckBox(self.page_einstellungen)
        self.checkBox_softphone_verwenden.setObjectName(u"checkBox_softphone_verwenden")
        self.checkBox_softphone_verwenden.setChecked(True)

        self.gridLayout.addWidget(self.checkBox_softphone_verwenden, 4, 1, 1, 1)

        self.label_loginid = QLabel(self.page_einstellungen)
        self.label_loginid.setObjectName(u"label_loginid")
        self.label_loginid.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_loginid, 2, 0, 1, 1)

        self.label_anmeldedaten = QLabel(self.page_einstellungen)
        self.label_anmeldedaten.setObjectName(u"label_anmeldedaten")
        self.label_anmeldedaten.setStyleSheet(u"font-weight: bold;")
        self.label_anmeldedaten.setAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_anmeldedaten, 0, 0, 1, 2)

        self.lineEdit_server = QLineEdit(self.page_einstellungen)
        self.lineEdit_server.setObjectName(u"lineEdit_server")
        self.lineEdit_server.setClearButtonEnabled(True)

        self.gridLayout.addWidget(self.lineEdit_server, 1, 1, 1, 1)

        self.label_server = QLabel(self.page_einstellungen)
        self.label_server.setObjectName(u"label_server")
        self.label_server.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout.addWidget(self.label_server, 1, 0, 1, 1)


        self.verticalLayout_5.addLayout(self.gridLayout)

        self.gridLayout_4 = QGridLayout()
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.comboBox_audio_ring = QComboBox(self.page_einstellungen)
        self.comboBox_audio_ring.setObjectName(u"comboBox_audio_ring")

        self.gridLayout_4.addWidget(self.comboBox_audio_ring, 3, 1, 1, 1)

        self.label_30 = QLabel(self.page_einstellungen)
        self.label_30.setObjectName(u"label_30")
        self.label_30.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_4.addWidget(self.label_30, 4, 0, 1, 1)

        self.horizontalLayout_10 = QHBoxLayout()
        self.horizontalLayout_10.setObjectName(u"horizontalLayout_10")
        self.pushButton_add_ringtone = QPushButton(self.page_einstellungen)
        self.pushButton_add_ringtone.setObjectName(u"pushButton_add_ringtone")

        self.horizontalLayout_10.addWidget(self.pushButton_add_ringtone)

        self.horizontalSpacer_6 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_10.addItem(self.horizontalSpacer_6)

        self.checkBox_sound_on_chatmessage = QCheckBox(self.page_einstellungen)
        self.checkBox_sound_on_chatmessage.setObjectName(u"checkBox_sound_on_chatmessage")
        self.checkBox_sound_on_chatmessage.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.horizontalLayout_10.addWidget(self.checkBox_sound_on_chatmessage)


        self.gridLayout_4.addLayout(self.horizontalLayout_10, 6, 1, 1, 1)

        self.comboBox_audio_out = QComboBox(self.page_einstellungen)
        self.comboBox_audio_out.setObjectName(u"comboBox_audio_out")

        self.gridLayout_4.addWidget(self.comboBox_audio_out, 1, 1, 1, 1)

        self.comboBox_audio_chattone = QComboBox(self.page_einstellungen)
        self.comboBox_audio_chattone.setObjectName(u"comboBox_audio_chattone")

        self.gridLayout_4.addWidget(self.comboBox_audio_chattone, 5, 1, 1, 1)

        self.label_24 = QLabel(self.page_einstellungen)
        self.label_24.setObjectName(u"label_24")
        self.label_24.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_4.addWidget(self.label_24, 1, 0, 1, 1)

        self.toolButton_audio_ringtone = QToolButton(self.page_einstellungen)
        self.toolButton_audio_ringtone.setObjectName(u"toolButton_audio_ringtone")
        icon17 = QIcon()
        icon17.addFile(u":/SF/play_circle.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.toolButton_audio_ringtone.setIcon(icon17)

        self.gridLayout_4.addWidget(self.toolButton_audio_ringtone, 4, 2, 1, 1)

        self.label_34 = QLabel(self.page_einstellungen)
        self.label_34.setObjectName(u"label_34")
        self.label_34.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_4.addWidget(self.label_34, 5, 0, 1, 1)

        self.toolButton_audio_out = QToolButton(self.page_einstellungen)
        self.toolButton_audio_out.setObjectName(u"toolButton_audio_out")
        self.toolButton_audio_out.setIcon(icon17)

        self.gridLayout_4.addWidget(self.toolButton_audio_out, 1, 2, 1, 1)

        self.comboBox_audio_ringtone = QComboBox(self.page_einstellungen)
        self.comboBox_audio_ringtone.setObjectName(u"comboBox_audio_ringtone")

        self.gridLayout_4.addWidget(self.comboBox_audio_ringtone, 4, 1, 1, 1)

        self.label_26 = QLabel(self.page_einstellungen)
        self.label_26.setObjectName(u"label_26")
        self.label_26.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_4.addWidget(self.label_26, 3, 0, 1, 1)

        self.comboBox_audio_in = QComboBox(self.page_einstellungen)
        self.comboBox_audio_in.setObjectName(u"comboBox_audio_in")

        self.gridLayout_4.addWidget(self.comboBox_audio_in, 2, 1, 1, 1)

        self.label_25 = QLabel(self.page_einstellungen)
        self.label_25.setObjectName(u"label_25")
        self.label_25.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.gridLayout_4.addWidget(self.label_25, 2, 0, 1, 1)

        self.toolButton_audio_ring = QToolButton(self.page_einstellungen)
        self.toolButton_audio_ring.setObjectName(u"toolButton_audio_ring")
        self.toolButton_audio_ring.setIcon(icon17)

        self.gridLayout_4.addWidget(self.toolButton_audio_ring, 3, 2, 1, 1)

        self.label_29 = QLabel(self.page_einstellungen)
        self.label_29.setObjectName(u"label_29")
        self.label_29.setStyleSheet(u"font-weight: bold;")

        self.gridLayout_4.addWidget(self.label_29, 0, 0, 1, 2)

        self.toolButton_audio_chattone = QToolButton(self.page_einstellungen)
        self.toolButton_audio_chattone.setObjectName(u"toolButton_audio_chattone")
        self.toolButton_audio_chattone.setIcon(icon17)

        self.gridLayout_4.addWidget(self.toolButton_audio_chattone, 5, 2, 1, 1)


        self.verticalLayout_5.addLayout(self.gridLayout_4)

        self.verticalLayout_22 = QVBoxLayout()
        self.verticalLayout_22.setObjectName(u"verticalLayout_22")
        self.label_35 = QLabel(self.page_einstellungen)
        self.label_35.setObjectName(u"label_35")
        self.label_35.setStyleSheet(u"font-weight: bold;")

        self.verticalLayout_22.addWidget(self.label_35)

        self.checkBox_animation = QCheckBox(self.page_einstellungen)
        self.checkBox_animation.setObjectName(u"checkBox_animation")

        self.verticalLayout_22.addWidget(self.checkBox_animation)


        self.verticalLayout_5.addLayout(self.verticalLayout_22)

        self.verticalLayout_23 = QVBoxLayout()
        self.verticalLayout_23.setObjectName(u"verticalLayout_23")
        self.label_autoaway = QLabel(self.page_einstellungen)
        self.label_autoaway.setObjectName(u"label_autoaway")
        font = QFont()
        font.setBold(True)
        self.label_autoaway.setFont(font)

        self.verticalLayout_23.addWidget(self.label_autoaway)

        self.horizontalLayout_16 = QHBoxLayout()
        self.horizontalLayout_16.setObjectName(u"horizontalLayout_16")
        self.label_36 = QLabel(self.page_einstellungen)
        self.label_36.setObjectName(u"label_36")

        self.horizontalLayout_16.addWidget(self.label_36)

        self.lineEdit_autoaway_timeout = QLineEdit(self.page_einstellungen)
        self.lineEdit_autoaway_timeout.setObjectName(u"lineEdit_autoaway_timeout")

        self.horizontalLayout_16.addWidget(self.lineEdit_autoaway_timeout)

        self.label_37 = QLabel(self.page_einstellungen)
        self.label_37.setObjectName(u"label_37")

        self.horizontalLayout_16.addWidget(self.label_37)

        self.lineEdit_autoaway_message = QLineEdit(self.page_einstellungen)
        self.lineEdit_autoaway_message.setObjectName(u"lineEdit_autoaway_message")

        self.horizontalLayout_16.addWidget(self.lineEdit_autoaway_message)

        self.horizontalLayout_16.setStretch(3, 1)

        self.verticalLayout_23.addLayout(self.horizontalLayout_16)


        self.verticalLayout_5.addLayout(self.verticalLayout_23)

        self.verticalSpacer_2 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_5.addItem(self.verticalSpacer_2)

        self.buttonBox_einstellungen = QDialogButtonBox(self.page_einstellungen)
        self.buttonBox_einstellungen.setObjectName(u"buttonBox_einstellungen")
        self.buttonBox_einstellungen.setStandardButtons(QDialogButtonBox.StandardButton.Reset|QDialogButtonBox.StandardButton.Save)

        self.verticalLayout_5.addWidget(self.buttonBox_einstellungen)

        self.verticalLayout_5.setStretch(7, 1)
        self.stackedWidget.addWidget(self.page_einstellungen)
        self.page_about = QWidget()
        self.page_about.setObjectName(u"page_about")
        self.page_about.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.verticalLayout_21 = QVBoxLayout(self.page_about)
        self.verticalLayout_21.setObjectName(u"verticalLayout_21")
        self.horizontalLayout_14 = QHBoxLayout()
        self.horizontalLayout_14.setObjectName(u"horizontalLayout_14")
        self.toolButton_aboutqt = QToolButton(self.page_about)
        self.toolButton_aboutqt.setObjectName(u"toolButton_aboutqt")

        self.horizontalLayout_14.addWidget(self.toolButton_aboutqt)

        self.label_lyperra = QLabel(self.page_about)
        self.label_lyperra.setObjectName(u"label_lyperra")
        self.label_lyperra.setPixmap(QPixmap(u":/SF/lyperra.png"))
        self.label_lyperra.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_14.addWidget(self.label_lyperra)


        self.verticalLayout_21.addLayout(self.horizontalLayout_14)

        self.textEdit_about = QTextEdit(self.page_about)
        self.textEdit_about.setObjectName(u"textEdit_about")
        self.textEdit_about.setFrameShape(QFrame.Shape.NoFrame)
        self.textEdit_about.setFrameShadow(QFrame.Shadow.Plain)
        self.textEdit_about.setLineWidth(0)
        self.textEdit_about.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.textEdit_about.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.textEdit_about.setReadOnly(True)

        self.verticalLayout_21.addWidget(self.textEdit_about)

        self.stackedWidget.addWidget(self.page_about)

        self.verticalLayout_3.addWidget(self.stackedWidget)


        self.horizontalLayout.addLayout(self.verticalLayout_3)

        LyperraClient.setCentralWidget(self.centralwidget)
        QWidget.setTabOrder(self.toolButton_anruf, self.toolButton_chat)
        QWidget.setTabOrder(self.toolButton_chat, self.toolButton_kontakte)
        QWidget.setTabOrder(self.toolButton_kontakte, self.toolButton_einstellungen)
        QWidget.setTabOrder(self.toolButton_einstellungen, self.tableView_anrufe)
        QWidget.setTabOrder(self.tableView_anrufe, self.comboBox_kollegenliste)
        QWidget.setTabOrder(self.comboBox_kollegenliste, self.toolButton_chat_hinzu)
        QWidget.setTabOrder(self.toolButton_chat_hinzu, self.lineEdit_chat)
        QWidget.setTabOrder(self.lineEdit_chat, self.pushButton_kontakte_alle)
        QWidget.setTabOrder(self.pushButton_kontakte_alle, self.pushButton_kontakte_oeffentlich)
        QWidget.setTabOrder(self.pushButton_kontakte_oeffentlich, self.pushButton_kontakte_benutzer)
        QWidget.setTabOrder(self.pushButton_kontakte_benutzer, self.pushButton_kontakte_privat)
        QWidget.setTabOrder(self.pushButton_kontakte_privat, self.lineEdit_kontakte_suche)
        QWidget.setTabOrder(self.lineEdit_kontakte_suche, self.toolButton_avatar)
        QWidget.setTabOrder(self.toolButton_avatar, self.pushButton_avatar_loeschen)
        QWidget.setTabOrder(self.pushButton_avatar_loeschen, self.lineEdit_vorname)
        QWidget.setTabOrder(self.lineEdit_vorname, self.lineEdit_nachname)
        QWidget.setTabOrder(self.lineEdit_nachname, self.lineEdit_server)
        QWidget.setTabOrder(self.lineEdit_server, self.lineEdit_loginid)
        QWidget.setTabOrder(self.lineEdit_loginid, self.checkBox_passwort_speichern)

        self.retranslateUi(LyperraClient)

        self.stackedWidget.setCurrentIndex(6)


        QMetaObject.connectSlotsByName(LyperraClient)
    # setupUi

    def retranslateUi(self, LyperraClient):
        LyperraClient.setWindowTitle(QCoreApplication.translate("LyperraClient", u"LyperraClient", None))
        self.toolButton_memyselfandi.setText(QCoreApplication.translate("LyperraClient", u"Me", None))
#if QT_CONFIG(shortcut)
        self.toolButton_memyselfandi.setShortcut(QCoreApplication.translate("LyperraClient", u"Ctrl+S", None))
#endif // QT_CONFIG(shortcut)
        self.toolButton_aktive_telefonate.setText(QCoreApplication.translate("LyperraClient", u"aktive\n"
"Telefonate", None))
        self.toolButton_anruf.setText(QCoreApplication.translate("LyperraClient", u"Anrufe", None))
        self.toolButton_chat.setText(QCoreApplication.translate("LyperraClient", u"Chat", None))
        self.toolButton_kontakte.setText(QCoreApplication.translate("LyperraClient", u"Kontakte", None))
        self.toolButton_log.setText(QCoreApplication.translate("LyperraClient", u"Log", None))
        self.toolButton_einstellungen.setText(QCoreApplication.translate("LyperraClient", u"Einstellungen", None))
        self.toolButton_about.setText(QCoreApplication.translate("LyperraClient", u"\u00dcber", None))
        self.label_battery_headset.setText("")
        self.label_battery_charging.setText("")
        self.label_battery_alert.setText("")
        self.label_battery_percent.setText(QCoreApplication.translate("LyperraClient", u"0 %", None))
        self.lineEdit_anruf.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Name/Nummer eingeben", None))
#if QT_CONFIG(tooltip)
        self.toolButton_rufliste.setToolTip(QCoreApplication.translate("LyperraClient", u"Wahlwiederholung", None))
#endif // QT_CONFIG(tooltip)
        self.toolButton_rufliste.setText("")
        self.label_anrufer.setText("")
        self.label_angerufener.setText("")
#if QT_CONFIG(tooltip)
        self.toolButton_hoehrer_auflegen.setToolTip(QCoreApplication.translate("LyperraClient", u"Auflegen oder Ablehnen", None))
#endif // QT_CONFIG(tooltip)
        self.toolButton_hoehrer_auflegen.setText("")
#if QT_CONFIG(tooltip)
        self.toolButton_hoehrer_abnehmen.setToolTip(QCoreApplication.translate("LyperraClient", u"Annehmen", None))
#endif // QT_CONFIG(tooltip)
        self.toolButton_hoehrer_abnehmen.setText("")
#if QT_CONFIG(shortcut)
        self.toolButton_hoehrer_abnehmen.setShortcut(QCoreApplication.translate("LyperraClient", u"Ctrl+S", None))
#endif // QT_CONFIG(shortcut)
        self.label_2.setText(QCoreApplication.translate("LyperraClient", u"Telefonate:", None))
        self.checkBox_dnd.setText(QCoreApplication.translate("LyperraClient", u"Bitte nicht st\u00f6ren (DND)", None))
        self.label_3.setText(QCoreApplication.translate("LyperraClient", u"Chat:", None))
        self.toolButton_verfuegbar.setText(QCoreApplication.translate("LyperraClient", u"verf\u00fcgbar", None))
        self.toolButton_abwesend.setText(QCoreApplication.translate("LyperraClient", u"abwesend", None))
        self.toolButton_dnd.setText(QCoreApplication.translate("LyperraClient", u"bitte nicht st\u00f6ren", None))
        self.lineEdit_abwesenheitsgrund.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"aktuelle Statusnachricht", None))
        self.lineEdit_chat_secretkey.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"geheimer Schl\u00fcssel", None))
        self.pushButton_import_chat.setText(QCoreApplication.translate("LyperraClient", u"Chat-Historie importieren", None))
        self.label.setText(QCoreApplication.translate("LyperraClient", u"prim\u00e4res Telefon:", None))
        self.label_33.setText(QCoreApplication.translate("LyperraClient", u"aktuelle Nummer:", None))
        self.label_10.setText(QCoreApplication.translate("LyperraClient", u"Gruppen:", None))
        self.label_13.setText(QCoreApplication.translate("LyperraClient", u"Umleitungen:", None))
        self.label_11.setText(QCoreApplication.translate("LyperraClient", u"Favoriten", None))
        self.label_12.setText(QCoreApplication.translate("LyperraClient", u"Funktionstasten", None))
        self.comboBox_rufliste_anrufe.setItemText(0, QCoreApplication.translate("LyperraClient", u"Alle", None))
        self.comboBox_rufliste_anrufe.setItemText(1, QCoreApplication.translate("LyperraClient", u"Eingehend", None))
        self.comboBox_rufliste_anrufe.setItemText(2, QCoreApplication.translate("LyperraClient", u"Ausgehend", None))
        self.comboBox_rufliste_anrufe.setItemText(3, QCoreApplication.translate("LyperraClient", u"Verpasst", None))
        self.comboBox_rufliste_anrufe.setItemText(4, QCoreApplication.translate("LyperraClient", u"Angenommen", None))

        self.comboBox_rufliste_gruppe.setItemText(0, QCoreApplication.translate("LyperraClient", u"Alle", None))

        self.label_9.setText(QCoreApplication.translate("LyperraClient", u"Rufliste", None))
        self.label_6.setText(QCoreApplication.translate("LyperraClient", u"Anrufe", None))
        self.label_8.setText(QCoreApplication.translate("LyperraClient", u"Gruppe", None))
        self.label_5.setText(QCoreApplication.translate("LyperraClient", u"Sortieren", None))
        self.comboBox_rufliste_sortieren.setItemText(0, QCoreApplication.translate("LyperraClient", u"Neueste oben", None))
        self.comboBox_rufliste_sortieren.setItemText(1, QCoreApplication.translate("LyperraClient", u"\u00c4lteste oben", None))

        self.comboBox_rufliste_zeitraum.setItemText(0, QCoreApplication.translate("LyperraClient", u"Alle", None))
        self.comboBox_rufliste_zeitraum.setItemText(1, QCoreApplication.translate("LyperraClient", u"Heute", None))
        self.comboBox_rufliste_zeitraum.setItemText(2, QCoreApplication.translate("LyperraClient", u"Letzte 7 Tage", None))
        self.comboBox_rufliste_zeitraum.setItemText(3, QCoreApplication.translate("LyperraClient", u"Letzte 30 Tage", None))

#if QT_CONFIG(tooltip)
        self.toolButton_rueckruf.setToolTip(QCoreApplication.translate("LyperraClient", u"R\u00fcckruf", None))
#endif // QT_CONFIG(tooltip)
        self.toolButton_rueckruf.setText(QCoreApplication.translate("LyperraClient", u"\u2192", None))
#if QT_CONFIG(tooltip)
        self.toolButton_add_to_contacts.setToolTip(QCoreApplication.translate("LyperraClient", u"in Telefonbuch eintragen", None))
#endif // QT_CONFIG(tooltip)
        self.toolButton_add_to_contacts.setText(QCoreApplication.translate("LyperraClient", u"\u2192", None))
        self.label_7.setText(QCoreApplication.translate("LyperraClient", u"Zeitraum", None))
        self.comboBox_kollegenliste.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"W\u00e4hle einen Chatpartner aus!", None))
        self.toolButton_chat_hinzu.setText("")
        self.lineEdit_chat.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Gib hier deine Nachricht ein.", None))
        self.pushButton_kontakte_alle.setText(QCoreApplication.translate("LyperraClient", u"Alle", None))
        self.pushButton_kontakte_oeffentlich.setText(QCoreApplication.translate("LyperraClient", u"Alle \u00f6ffentlichen", None))
        self.pushButton_kontakte_benutzer.setText(QCoreApplication.translate("LyperraClient", u"Benutzer", None))
        self.pushButton_kontakte_privat.setText(QCoreApplication.translate("LyperraClient", u"Privat", None))
        self.lineEdit_kontakte_suche.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Name/Nummer eingeben", None))
        self.toolButton_kontakt_del.setText("")
        self.toolButton_kontakt_add.setText("")
        self.label_14.setText(QCoreApplication.translate("LyperraClient", u"Kontakt", None))
        self.label_15.setText(QCoreApplication.translate("LyperraClient", u"Vorname", None))
        self.label_16.setText(QCoreApplication.translate("LyperraClient", u"Nachname", None))
        self.label_17.setText(QCoreApplication.translate("LyperraClient", u"Firma", None))
        self.label_18.setText(QCoreApplication.translate("LyperraClient", u"Anschrift", None))
        self.label_19.setText(QCoreApplication.translate("LyperraClient", u"Stra\u00dfe", None))
        self.label_20.setText(QCoreApplication.translate("LyperraClient", u"Postleitzahl", None))
        self.label_21.setText(QCoreApplication.translate("LyperraClient", u"Stadt", None))
        self.label_22.setText(QCoreApplication.translate("LyperraClient", u"Bundesland", None))
        self.label_23.setText(QCoreApplication.translate("LyperraClient", u"Telefon", None))
        self.toolButton_kontakt_rufnummer.setText(QCoreApplication.translate("LyperraClient", u"Rufnummer", None))
        self.toolButton_kontakt_nummer_privat.setText(QCoreApplication.translate("LyperraClient", u"Privat", None))
        self.toolButton_kontakt_nummer_mobil.setText(QCoreApplication.translate("LyperraClient", u"Mobil", None))
        self.label_27.setText(QCoreApplication.translate("LyperraClient", u"Fax", None))
        self.label_28.setText(QCoreApplication.translate("LyperraClient", u"E-Mail", None))
        self.toolButton_kontakt_email.setText(QCoreApplication.translate("LyperraClient", u"E-Mail", None))
        self.toolButton_kontakt_url.setText(QCoreApplication.translate("LyperraClient", u"URL", None))
        self.label_31.setText(QCoreApplication.translate("LyperraClient", u"Kommentar", None))
        self.label_32.setText(QCoreApplication.translate("LyperraClient", u"Kommentar", None))
        self.textEdit_log.setMarkdown("")
        self.textEdit_log.setHtml(QCoreApplication.translate("LyperraClient", u"<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
"<html><head><meta name=\"qrichtext\" content=\"1\" /><meta charset=\"utf-8\" /><style type=\"text/css\">\n"
"p, li { white-space: pre-wrap; }\n"
"hr { height: 1px; border-width: 0; }\n"
"li.unchecked::marker { content: \"\\2610\"; }\n"
"li.checked::marker { content: \"\\2612\"; }\n"
"</style></head><body style=\" font-family:'Segoe UI'; font-size:9pt; font-weight:400; font-style:normal;\">\n"
"<p style=\"-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><br /></p></body></html>", None))
        self.pushButton_log_trenner.setText(QCoreApplication.translate("LyperraClient", u"Trenner einf\u00fcgen", None))
        self.pushButton_log_clear.setText(QCoreApplication.translate("LyperraClient", u"L\u00f6schen", None))
        self.label_4.setText(QCoreApplication.translate("LyperraClient", u"Avatar", None))
        self.toolButton_avatar.setText("")
        self.label_vorname.setText(QCoreApplication.translate("LyperraClient", u"Vorname", None))
        self.label_nachname.setText(QCoreApplication.translate("LyperraClient", u"Nachname", None))
        self.label_profil.setText(QCoreApplication.translate("LyperraClient", u"Profil", None))
        self.lineEdit_vorname.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Vorname", None))
        self.lineEdit_nachname.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Nachname", None))
        self.lineEdit_loginid.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Login-ID", None))
        self.checkBox_passwort_speichern.setText(QCoreApplication.translate("LyperraClient", u"Passwort speichern", None))
        self.checkBox_softphone_verwenden.setText(QCoreApplication.translate("LyperraClient", u"Softphone verwenden", None))
        self.label_loginid.setText(QCoreApplication.translate("LyperraClient", u"Login-ID", None))
        self.label_anmeldedaten.setText(QCoreApplication.translate("LyperraClient", u"Anmeldedaten", None))
        self.lineEdit_server.setPlaceholderText(QCoreApplication.translate("LyperraClient", u"Server", None))
        self.label_server.setText(QCoreApplication.translate("LyperraClient", u"Server", None))
        self.label_30.setText(QCoreApplication.translate("LyperraClient", u"Klingelton", None))
        self.pushButton_add_ringtone.setText(QCoreApplication.translate("LyperraClient", u"Ton hinzuf\u00fcgen", None))
        self.checkBox_sound_on_chatmessage.setText(QCoreApplication.translate("LyperraClient", u"Ton f\u00fcr neue Chat-Nachicht wiedergeben", None))
        self.label_24.setText(QCoreApplication.translate("LyperraClient", u"Lautsprecher", None))
        self.toolButton_audio_ringtone.setText("")
        self.label_34.setText(QCoreApplication.translate("LyperraClient", u"Nachrichtenton", None))
        self.label_26.setText(QCoreApplication.translate("LyperraClient", u"Klingeln", None))
        self.label_25.setText(QCoreApplication.translate("LyperraClient", u"Mikrofon", None))
        self.toolButton_audio_ring.setText("")
        self.label_29.setText(QCoreApplication.translate("LyperraClient", u"Audio", None))
        self.toolButton_audio_chattone.setText("")
        self.label_35.setText(QCoreApplication.translate("LyperraClient", u"Visuell", None))
        self.checkBox_animation.setText(QCoreApplication.translate("LyperraClient", u"Animationen", None))
        self.label_autoaway.setText(QCoreApplication.translate("LyperraClient", u"Auto-Abwesend (Abschalten mit \"0\", NUR WINDOWS!)", None))
        self.label_36.setText(QCoreApplication.translate("LyperraClient", u"Minuten:", None))
        self.label_37.setText(QCoreApplication.translate("LyperraClient", u"Nachricht:", None))
        self.toolButton_aboutqt.setText(QCoreApplication.translate("LyperraClient", u"\u00dcber QT...", None))
        self.label_lyperra.setText("")
    # retranslateUi

