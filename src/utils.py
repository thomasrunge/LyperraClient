# SPDX-FileCopyrightText: 2026 Thomas Runge <tom@truwo.de>
#
# SPDX-License-Identifier: GPL-3.0-or-later

import getpass
import keyring
import phonenumbers
from phonenumbers import geocoder
import platform
import re


def format_duration(duration: int) -> str:
    hours = duration // 3600
    minutes = (duration % 3600) // 60
    seconds = duration % 60
    if hours > 0:
        return f"{hours} Std. {minutes:02d} Min. {seconds:02d} Sek."
    return f"{minutes} Min. {seconds:02d} Sek."


def format_rufnummer(sf_number: str | None) -> str:
    if not sf_number:
        return "(Nummer unterdrückt)"

    try:
        number = phonenumbers.parse(sf_number, "DE")
        location = geocoder.description_for_number(number, "de")
        if sf_number.startswith("0049") or False == sf_number.startswith("0"):
            number = str(
                phonenumbers.format_number(
                    number,
                    phonenumbers.PhoneNumberFormat.NATIONAL
                )
            )
        else:
            number = str(
                phonenumbers.format_number(
                    number,
                    phonenumbers.PhoneNumberFormat.INTERNATIONAL
                )
            )
        if location:
            return f"{number} ({location})"
        return number
    except:
        return sf_number


def normalisiere_rufnummer(s: str) -> str:
    s = s.strip()
    if s.startswith("+"):
        s = "00" + s[1:]
    return re.sub(r"[^0-9]", "", s)

def keyring_available() -> bool:
    try:
        return not isinstance(keyring.get_keyring(), keyring.backends.fail.Keyring)
    except Exception:
        return False

def make_xmpp_resource(resource: str) -> str:
    parts = [resource, platform.node()]
    try:
        username = getpass.getuser()
    except OSError:
        username = ""
    if username:
        parts.append(username)
    return re.sub(r"[^\w.-]", "_", "-".join(parts))


LICENSE = """

Copyright (C) 2026 Thomas Runge, tom@truwo.de

Lyperra Client is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version (`GPL-3.0-or-later`).

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without
even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not,
see <https://www.gnu.org/licenses/>. The full license text is included in the file LICENSE.

Feel free to contribute. Please open an issue or a pull request. By contributing you agree that your
contribution is licensed under the same terms.
"""
