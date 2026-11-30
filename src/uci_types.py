# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Data types of the UCI/UCP wire protocol used by LyperraClient.

This module contains only the identifiers and literal values that are exchanged
on the wire and are therefore required for interoperability with a STARFACE
server. The definitions were derived from the API documentation published and
operated by STARFACE GmbH:

* https://api.starface.de/ - online API description of the UCI/UCP interface
* https://knowledge.starface.de/pages/viewpage.action?pageId=46564626 -
  knowledge base page providing the UCI demo client including annotated source code

Additional details were confirmed by observing the protocol traffic.

No vendor documentation, comments or descriptions are reproduced here. STARFACE
is a trademark of STARFACE GmbH; this project is not affiliated with, endorsed
by or supported by STARFACE GmbH.
"""

from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/CallInfoState.html
class CallInfoState(str, Enum):
    RINGING = "RINGING"
    ACTIVE = "ACTIVE"
    ON_HOLD = "ON_HOLD"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/CallListEntryDirection.html
class CallListEntryDirection(str, Enum):
    INBOUND = "INBOUND"
    OUTBOUND = "OUTBOUND"
    BOTH = "BOTH"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/CallListEntryResult.html
class CallListEntryResult(str, Enum):
    ANSWERED = "ANSWERED"
    MISSED = "MISSED"
    BOTH = "BOTH"
    WITH_COMMENT = "WITH_COMMENT"
    CALLED_BACK = "CALLED_BACK"
    WITHOUT_COMMENT = "WITHOUT_COMMENT"
    NOT_CALLED_BACK = "NOT_CALLED_BACK"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/CallState.html
class CallState(str, Enum):
    INCOMING = "INCOMING"
    OUTGOING = "OUTGOING"
    RINGING = "RINGING"
    RINGBACK = "RINGBACK"
    CONNECTED = "CONNECTED"
    PARKED = "PARKED"
    CONFERENCE_ACTIVE = "CONFERENCE_ACTIVE"
    LOGIN_LOGOUT = "LOGIN_LOGOUT"
    MUSICONHOLD_TEST = "MUSICONHOLD_TEST"
    VOICEMAIL_LINKED = "VOICEMAIL_LINKED"
    VOICEMAIL_MAIN = "VOICEMAIL_MAIN"
    CONSULT = "CONSULT"
    CONFERENCE_CONSULT = "CONFERENCE_CONSULT"
    CONFERENCE_INACTIVE = "CONFERENCE_INACTIVE"
    CCBS = "CCBS"
    HANGUP = "HANGUP"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/ChatPresence.html
class ChatPresence(str, Enum):
    UNAVAILABLE = "UNAVAILABLE"
    AVAILABLE = "AVAILABLE"
    FREE_FOR_CHAT = "FREE_FOR_CHAT"
    AWAY = "AWAY"
    EXTENDED_AWAY = "EXTENDED_AWAY"
    DO_NOT_DISTURB = "DO_NOT_DISTURB"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/ForwardType.html
class ForwardType(str, Enum):
    NONE = "NONE"
    CFI = "CFI"
    CFU = "CFU"
    CFB = "CFB"
    CFNR = "CFNR"
    PICKUP = "PICKUP"
    BLINDTRANSFER = "BLINDTRANSFER"
    TRANSFER = "TRANSFER"
    BL_BACK = "BL_BACK"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/FunctionKeyState.html
class FunctionKeyState(str, Enum):
    INVALID = "INVALID"
    UNAVAILABLE = "UNAVAILABLE"
    INACTIVE = "INACTIVE"
    FLASHY = "FLASHY"
    ACTIVE = "ACTIVE"
    QUEUE_PAUSE = "QUEUE_PAUSE"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/FunctionKeyType.html
class FunctionKeyType(str, Enum):
    BUSY_LAMP_FIELD = "BUSY_LAMP_FIELD"
    QUICK_DIAL = "QUICK_DIAL"
    GROUP_LOGIN = "GROUP_LOGIN"
    SIGNAL_NUMBER = "SIGNAL_NUMBER"
    MODULE_ACTIVATION = "MODULE_ACTIVATION"
    DO_NOT_DISTURB = "DO_NOT_DISTURB"
    COMPLETION_OF_CALLS_TO_BUSY_SUBSCRIBER = "COMPLETION_OF_CALLS_TO_BUSY_SUBSCRIBER"
    PARK_AND_ORBIT = "PARK_AND_ORBIT"
    FORWARD_CALL_UNCONDITIONAL = "FORWARD_CALL_UNCONDITIONAL"
    FORWARD_CALL_BUSY = "FORWARD_CALL_BUSY"
    FORWARD_CALL_NO_RESPONSE = "FORWARD_CALL_NO_RESPONSE"
    FORWARD_NUMBER_UNCONDITIONAL = "FORWARD_NUMBER_UNCONDITIONAL"
    SEPARATOR = "SEPARATOR"
    PHONE_CONTACT_SEARCH = "PHONE_CONTACT_SEARCH"
    PHONE_CONTACT_LIST = "PHONE_CONTACT_LIST"
    PHONE_CALLLIST_INCOMING = "PHONE_CALLLIST_INCOMING"
    PHONE_CALLLIST_MISSED = "PHONE_CALLLIST_MISSED"
    PHONE_CALLLIST_OUTGOING = "PHONE_CALLLIST_OUTGOING"
    PHONE_GENERIC_URL = "PHONE_GENERIC_URL"
    PHONE_DTMF = "PHONE_DTMF"
    FORWARD_TO_TARGET = "FORWARD_TO_TARGET"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/OrderDirection.html
class OrderDirection(str, Enum):
    ASCENDING = "ASCENDING"
    DESCENDING = "DESCENDING"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/RedirectSettingDestinationType.html
class RedirectSettingDestinationType(str, Enum):
    VOICEMAIL = "VOICEMAIL"
    PHONENUMBER = "PHONENUMBER"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/RedirectSettingType.html
class RedirectSettingType(str, Enum):
    ALWAYS = "ALWAYS"
    BUSY = "BUSY"
    TIMEOUT = "TIMEOUT"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/SoftPhoneNatType.html
class SoftPhoneNatType(str, Enum):
    DEFAULT = "DEFAULT"
    YES = "YES"
    NO = "NO"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/TelephonyState.html
class TelephonyState(str, Enum):
    UNAVAILABLE = "UNAVAILABLE"
    AVAILABLE = "AVAILABLE"
    RINGING = "RINGING"
    ACTIVE = "ACTIVE"
    QUEUE_PAUSE = "QUEUE_PAUSE"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/UserDataSearchType.html
class UserDataSearchType(str, Enum):
    SearchByName = "SearchByName"
    SearchByEmail = "SearchByEmail"
    SearchByPhoneNumber = "SearchByPhoneNumber"
    SearchByJabberId = "SearchByJabberId"
    SearchByAccountId = "SearchByAccountId"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/CallListEntryProperties.html
class CallListEntryProperties(str, Enum):
    id = "id"
    calledNumber = "calledNumber"
    callerNumber = "callerNumber"
    callDescription = "callDescription"
    startTime = "startTime"
    duration = "duration"
    direction = "direction"
    result = "result"
    voicemailId = "voicemailId"
    groupId = "groupId"
    callerJabberId = "callerJabberId"
    calledBack = "calledBack"
    comment = "comment"
    answeredBy = "answeredBy"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/Positionable.html
class Positionable(BaseModel):
    position: int = 0


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/values/GroupRestriction.html
class GroupRestriction:
    NON_GROUP: str = "NON_GROUP"


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/Call.html
class Call(BaseModel):
    id: str | None = None
    state: CallState | None = None
    timestamp: datetime | None = None
    calledNumber: str | None = ""
    calledName: str | None = ""
    callerNumber: str | None = ""
    callerName: str | None = ""
    groupId: str | None = ""
    peerNames: list[str] | None = None
    channelNames: list[str] | None = None
    sipCallIds: list[str] | None = None
    caller: bool | None = False
    connectedTimestamp: datetime | None = None
    recorded: bool | None = False
    recorder: bool | None = False
    recordOwner: bool | None = False
    avatarHash: str | None = ""
    doorlineCamUrl: str | None = ""
    doorlineDtmfCode: str | None = ""
    doorlineImageProviderId: int | None = None
    forwardType: ForwardType | None = ForwardType.NONE
    forwarderCallerIdName: str | None = ""
    forwarderCallerIdNumber: str | None = ""
    conferenceRoomId: str | None = ""
    conferenceAdmin: bool = False
    referenceOfConsultation: str | None = ""
    duration: int = 0
    internalCall: bool = False
    consultationCall: bool = False
    jabberId: str | None = ""
    accountId: str | None = ""


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/CallInfo.html
class CallInfo(BaseModel):
    state: CallInfoState | None = None
    duration: int = 0
    number: str | None = ""
    description: str | None = ""
    accountId: int | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/CallListEntry.html
class CallListEntry(BaseModel):
    id: str | None = None
    calledNumber: str | None = ""
    callerNumber: str | None = ""
    callDescription: str | None = ""
    startTime: datetime | None = None
    duration: int = 0
    direction: CallListEntryDirection | None = None
    result: CallListEntryResult | None = None
    voicemailId: str | None = ""
    groupId: str | None = ""
    callerJabberId: str | None = ""
    callPartnerAccountId: str | None = ""
    answeredBy: str | None = ""
    comment: str | None = ""
    commentAuthor: str | None = ""
    commentModified: datetime | None = None
    calledBack: bool = False
    calledBackAuthor: str | None = ""
    calledBackModified: datetime | None = None

    @field_validator("direction", "result", mode="before")
    @classmethod
    def _validate_enums(cls, v):
        if v == "":
            return None
        return v


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/CallList.html
class CallList(BaseModel):
    startBefore: datetime | None = None
    startAfter: datetime | None = None
    directionRestriction: CallListEntryDirection | None = None
    resultRestriction: CallListEntryResult | None = None
    groupRestriction: str | None = ""
    orderProperty: CallListEntryProperties | None = None
    orderDirection: OrderDirection | None = None
    countOffset: int = 0
    countLimit: int = 0
    totalCount: int = 0
    entries: list[CallListEntry] | None = None

    @field_validator("directionRestriction", "resultRestriction", "orderProperty", "orderDirection", mode="before")
    @classmethod
    def _validate_enums(cls, v):
        if v == "":
            return None
        return v


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/ConferenceCall.html
class ConferenceCall(BaseModel):
    id: str | None = None
    number: str | None = ""
    name: str | None = ""
    listening: bool | None = True
    muted: bool | None = False
    talking: bool | None = False
    wantToSpeak: int | None = 0
    admin: bool | None = False
    state: CallState | None = None
    roomId: str | None = None
    enteredTimestamp: datetime | None = None
    duration: int = 0
    jabberId: str | None = ""
    avatarHash: str | None = ""
    accountId: str | None = ""


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/UserState.html
class UserState(BaseModel):
    accountId: int = 0
    doNotDisturbSetting: bool = False
    redirectAlwaysActive: bool = False
    chatPresence: ChatPresence | None = ChatPresence.UNAVAILABLE
    chatPresenceMessage: str | None = ""
    avatarHash: str | None = ""
    telephonyState: TelephonyState | None = None

    @field_validator("telephonyState", mode="before")
    @classmethod
    def _validate_telephony_state(cls, v):
        if not v:
            return TelephonyState.UNAVAILABLE
        return v


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/FunctionKey.html
class FunctionKey(Positionable):
    id: str | None = None
    name: str | None = None
    state: FunctionKeyState | None = None
    type: FunctionKeyType | None = None
    chatId: str | None = None
    email: str | None = None
    phoneNumber: str | None = None
    phoneNumber2: str | None = None
    mobilePhoneNumber: str | None = None
    homePhoneNumber: str | None = None
    internalPhoneNumber: str | None = None
    fax: str | None = None
    userState: UserState = Field(default_factory=UserState)
    imageHash: str | None = ""
    position: int = 0


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/PhoneNumber.html
class PhoneNumber(BaseModel):
    id: str | None = None
    number: str | None = None
    groupId: str | None = ""


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/GroupSetting.html
class GroupSetting(BaseModel):
    id: str | None = None
    name: str | None = None
    loggedOn: bool = False
    logonId: str | None = None
    phoneNumbers: list[PhoneNumber] | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/Image.html
class Image(BaseModel):
    data: bytes | None = None
    mimeType: str | None = None
    hash: str | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/Mailbox.html
class Mailbox(BaseModel):
    id: str | None = None
    name: str | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/MessageWaitingIndicationInfo.html
class MessageWaitingIndicationInfo(BaseModel):
    messageWatingIndication: str | None = None
    voiceMailBoxId: str | None = None
    voiceMailBoxName: str | None = None
    newMessagesCount: str | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/RedirectSetting.html
class RedirectSetting(BaseModel):
    type: RedirectSettingType | None = None
    calledNumber: str | None = None
    distinctCalledNumber: str | None = None
    calledNumberId: str | None = None
    groupId: str | None = ""
    enabled: bool = False
    destinationType: RedirectSettingDestinationType | None = None
    destination: str | None = ""
    mailboxes: list[Mailbox] | None = None
    timeout: int = 0
    lastDestinationMailbox: str | None = ""
    lastDestinationNumber: str | None = ""


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/SoftPhoneConfig.html
class SoftPhoneConfig(BaseModel):
    sipUserId: str | None = None
    sipPassword: str | None = None
    sipIP: str | None = None
    sipPort: int = 0


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/SoftPhoneRegistrationInfo.html
class SoftPhoneRegistrationInfo(BaseModel):
    sipUserId: str | None = None


# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/SoftPhoneSetting.html
class SoftPhoneSetting(BaseModel):
    softPhoneId: str | None = None
    codecs: str | None = None
    natType: SoftPhoneNatType | None = None

# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/UserData.html
class UserData(BaseModel):
    accountId: int = 0
    jabberId: str | None = None
    firstName: str | None = None
    lastName: str | None = None
    email: str | None = None
    primaryInternalNumberId: int | None = None
    primaryExternalNumberId: int | None = None
    phoneNumbers: list["UserPhoneNumber"] | None = None

# API-Doku: https://api.starface.de/uci-3.0.5/de/starface/integration/uci/java/v30/types/UserPhoneNumber.html
class UserPhoneNumber(BaseModel):
    telephoneNumberId: int = 0
    isInternalNumber: bool = False
    isFaxNumber: bool = False
    phoneNumber: str | None = None
    localPrefix: str | None = None
    nationalPrefix: str | None = None

class XmppMessage(BaseModel):
    jid: str
    resource: str | None = None
    to: str | None = None
    body: str = Field(repr=False)  # Chat-Inhalt nicht in str()/repr(), damit er nicht im Log landet
    type: str
    thread: str | None = None
    id: str | None = None
    timestamp: datetime
    external_id: str | None = None
    is_own: bool = False

class XmppShow(str, Enum):
    AVAILABLE = "available"
    CHAT = "chat"
    AWAY = "away"
    XA = "xa"
    DND = "dnd"
    UNAVAILABLE = "unavailable"

    def to_chat_presence(self) -> ChatPresence:
        mapping = {
            XmppShow.AVAILABLE: ChatPresence.AVAILABLE,
            XmppShow.CHAT: ChatPresence.FREE_FOR_CHAT,
            XmppShow.AWAY: ChatPresence.AWAY,
            XmppShow.XA: ChatPresence.EXTENDED_AWAY,
            XmppShow.DND: ChatPresence.DO_NOT_DISTURB,
            XmppShow.UNAVAILABLE: ChatPresence.UNAVAILABLE,
        }
        return mapping[self]

class XmppStatus(BaseModel):
    jid: str
    resource: str
    show: XmppShow
    status: str | None = None
    priority: int = 0
    timestamp: datetime
