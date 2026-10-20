# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Data models of the STARFACE REST API used by LyperraClient.

The classes below mirror the request/response schemas of the STARFACE REST
API. They contain only the information that is required for interoperability
with a STARFACE server: schema and field names, types, optionality and the
literal enum values transmitted on the wire.

The official, STARFACE-operated API description is available at
https://knowledge.starface.de/display/SWD/Beschreibung+der+REST+Schnittstelle
and in the Swagger compatible YAML-REST-API at https://[yourstarfaceaddress]/yaml
please refer to it for the semantics of the individual fields. Vendor
documentation texts are intentionally not reproduced in this file.

STARFACE is a trademark of STARFACE GmbH; this project is not affiliated
with, endorsed by or supported by STARFACE GmbH.
"""

from enum import StrEnum

from pydantic import AwareDatetime, BaseModel


class DisplayKey(StrEnum):
    NAME = 'NAME'
    SURNAME = 'SURNAME'
    SALUTATION = 'SALUTATION'
    TITLE = 'TITLE'
    EMAIL = 'EMAIL'
    COUNTRY = 'COUNTRY'
    CITY = 'CITY'
    STATE = 'STATE'
    POSTAL_CODE = 'POSTAL_CODE'
    STREET = 'STREET'
    URL = 'URL'
    COMPANY = 'COMPANY'
    MESSENGER = 'MESSENGER'
    BIRTHDAY = 'BIRTHDAY'
    NOTE = 'NOTE'
    JOB_TITLE = 'JOB_TITLE'
    PHONE_NUMBER = 'PHONE_NUMBER'
    PRIVATE_PHONE_NUMBER = 'PRIVATE_PHONE_NUMBER'
    OFFICE_PHONE_NUMBER = 'OFFICE_PHONE_NUMBER'
    MOBILE_PHONE_NUMBER = 'MOBILE_PHONE_NUMBER'
    FAX_NUMBER = 'FAX_NUMBER'
    DESCRIPTION = 'DESCRIPTION'
    USER_DEFINED = 'USER_DEFINED'


class Attribute(BaseModel):
    displayKey: DisplayKey
    name: str
    value: str | None = None
    additionalValues: dict[str, str] | None = None
    i18nDisplayName: str | None = None


class Block(BaseModel):
    name: str | None = None
    resourceKey: str | None = None
    attributes: list[Attribute]


class Tag(BaseModel):
    id: str | None = None
    name: str
    alias: str | None = None
    owner: str | None = None


class ContactSummary(BaseModel):
    id: str
    summaryValues: list[str]
    phoneNumberValues: list[str]
    additionalValues: dict[str, str]


class Sortdirection(StrEnum):
    ASC = 'ASC'
    DESC = 'DESC'


class RequestMetadata(BaseModel):
    page: int
    pagesize: int
    sort: str | None = None
    sortdirection: Sortdirection
    totalPages: int


class User(BaseModel):
    idpFallbackAllowed: bool | None = None
    id: int | None = None
    personId: str | None = None
    language: str
    email: str
    password: str | None = None
    login: str
    namespace: str | None = None
    familyName: str
    firstName: str
    missedCallReport: bool | None = None
    faxCallerId: str | None = None
    faxHeader: str | None = None
    faxCoverPage: bool | None = None
    faxEmailJournal: bool | None = None
    licenseType: str | None = None
    createdAt: AwareDatetime | None = None


class StarfaceType(StrEnum):
    WinClient = 'WinClient'
    LinuxClient = 'LinuxClient'
    MacClient = 'MacClient'
    SFiphone = 'SFiphone'
    SFandroid = 'SFandroid'


class PhoneAssignment(BaseModel):
    userId: int
    phoneId: int
    active: bool
    phoneName: str
    phoneType: str | None = None
    starfaceType: StarfaceType | None = None
    isIFMC: bool


class Contact(BaseModel):
    id: str | None = None
    jabberId: str | None = None
    editable: bool
    accountId: int | None = None
    primaryInternalNumber: str | None = None
    primaryExternalNumber: str | None = None
    tags: list[Tag]
    blocks: list[Block]


class ContactList(BaseModel):
    metadata: RequestMetadata | None = None
    summaryBlockSchema: Block | None = None
    phoneNumbersBlockSchema: Block | None = None
    contacts: list[ContactSummary]
