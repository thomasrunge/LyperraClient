![LyperraClient](/ui/lyperra.png)

<b>Make it exist first, you can make it good later.</b>


### Introduction

For many years Starface promised a Linux client for their great PBX. It never came and probably never will. Since then
I had to use and keep a Windows installation just for that, as I'm a real Linux desktop user since ages. Then I
stumbled across the REST API and the Starface UCI democlient, which includes Java source. Both are official
projects and APIs published by Starface. No reverse engineering, decompiling, network analyzing running clients
are required to build an own softphone client.

As Python is my preferred language, I decided to write a Python client for Starface PBX. It is far from complete,
it just serves my needs: normal calls, including searching the company phone book, displaying state of colleagues,
chat (no group chats) and an occasional conference call.

The client is based on [Python 3](https://www.python.org/), [pjsua2](https://docs.pjsip.org/en/latest/pjsua2/intro.html) as
[SIP stack](https://en.wikipedia.org/wiki/Session_Initiation_Protocol),
and the great [QT cross-platform application development framework](https://www.qt.io/development/qt-framework) with
it's Python version [PySide6](https://doc.qt.io/qtforpython-6/). Because of Python we are kind of cross platform as
well. My main target is Linux, but it should work on Windows, MacOS or the BSDs as well. Biggest problem is that you have
to manually compile `pjsua2` with TLS support, which is easy on Linux but a PITA on Windows. I didn't even try
a local compile after reading that documentation. But I managed to configure an Action build workflow on GitHub.
Grab your build there. All other dependencies are available via `pip` on the major platforms.


### Installation

#### Installation notes on Windows

##### Option A: Standalone Package (Recommended)
You can download the pre-packaged standalone release (`LyperraClient-v<version>-Windows-x64.zip`) from **GitHub Releases** or **Actions Artifacts**.
* Extract the ZIP archive anywhere on your system.
* Run `LyperraClient.exe` (includes Qt, PJSIP with TLS/SRTP, and `hidapi.dll` v0.15 for headset support – no Python installation required).

##### Option B: Running from Source
If you want to run from source, you can install the pre-compiled `pjsua2` wheel built via GitHub Actions (`.github/workflows/build-pjsua2-windows.yml`):

```powershell
pip install path\to\pjsua2-2.17-cp312-cp312-win_amd64.whl
pip install -r requirements.txt
```

*(Note: Generic PyPI packages like `pjsua2-python` usually lack TLS/SRTP support and will not work properly with Starface.)*

To use supported headsets, fetch `hidapi.dll` (v0.14+) from [GitHub:libusb/hidapi](https://github.com/libusb/hidapi/releases) and place it in the LyperraClient directory.


#### Installation notes on Linux

You have to compile pjsua2 by yourself. Install these packages first:

```bash
sudo apt install build-essential swig pkg-config libssl-dev libasound2-dev python3-dev python3-venv uuid-dev libhidapi-hidraw0`
```
`libhidapi-hidraw0` is only required if you want to use one of the supported headsets. Make sure you get at least version 0.14.

These are your next steps:

```bash
cd $(PATH_TO_DEV)
git clone https://github.com/pjsip/pjproject.git
cd pjproject
git checkout 2.17   # current stable version
echo "export CFLAGS += -fPIC" > user.mak
```

It is recommended to increase PJMEDIA_AUD_DEV_MAX_DEVS to more then the default 64:
```bash
echo "#define PJMEDIA_AUD_DEV_MAX_DEVS 128" >> pjlib/include/pj/config_site.h
```
AND change `MAX_DEV_COUNT` in `pjsip/src/pjsua2/media.cpp` to the same value.


```bash
./configure --enable-shared
make dep
make
sudo make install
sudo ldconfig
cd pjsip-apps/src/swig/python
make
python3 setup.py build
```

Now fetch LyperraClient and requirements:

install to your current active `venv`:

```bash
cd $(PATH_TO_DEV)
git clone https://github.com/thomasrunge/lyperraclient.git
cd LyperraClient
python3 -m venv .venv
source ~/.venv/bin/activate
pip install -r requirements.txt
cd $(PATH_TO_DEV)/pjproject/pjsip-apps/src/swig/python
python setup.py install
```

#### Importing existing chat history

The original chat history is locally stored in an encrypted [sqlcipher](https://www.zetetic.net/sqlcipher/) database.
Lyperra is capable to import that data to it's own database.

On Windows:

It works out of the box, if you have a licensed Starface Client installed (if not, there wouldn't be a
chat history anyway).

On other platforms:

You have to bring the decryption key or the file `STARFACE.Domain.dll` from your licensed Starface Windows-Client
installation and put it into Lyperra's directory.
Of course you also need the file with the chat history data. On Windows it is located in
`%APPDATA%\STARFACE GmbH\WinApp\ChatHistory`. There should be just one file, bring it over to Lyperra's directory.

> [!NOTE]
> I will not provide the key or any information how to obtain it.

(Descriptions on how to import data from a MacOS installation is highly welcome!)

#### Supporting Headsets

Headset-Code is completely Vibe-coded, I have no clue about any USB-protocol. Existing code should work
with any device that reports itself as "Telephony" device. Special support is included for headsets I have
access to: the Jabra PRO 935, the Jabra Evolve2 40 (Mono) and the EPOS IMPACT 5000 (via its USB dongle
IMPACT D1).

If several of them are connected, the first one found is used.

Tha Jabra PRO 935 and the EPOS report battery state, the Evolve2 40 has no battery. Battery state is not
covered by Telephony-HID, we always need special support for that.

On the Evolve2 40 the microphone boom arm has no position status, every move (up or down)
is reported as a mute toggle while a call is active, and the client simply toggles the call mute on every pulse. The
mute state of the headset itself (LED on the cable) is not mirrored.

**Feel free to extend support for these or other headsets.**

Audio-device changes reported by Qt are debounced and refresh the softphone's device list. If a headset HID connection
was lost during a USB re-enumeration, the client also reconnects it and restores the current call/ringing state.

On Linux you have to prepare your system for the client to run without root permissions. We need a udev-rule for
the HID interface so it can access the headset.

Edit
```
/etc/udev/rules.d/50-jabra.rules
```
and add
```
# Jabra PRO 935, Evolve2 40 (Vendor ID 0b0e = GN Netcom / Jabra)
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="0b0e", MODE="0660", TAG+="uaccess"
```
Same with any other, f.e. the EPOS (`/etc/udev/rules.d/51-epos.rules`):
```
# EPOS IMPACT 5000 (Vendor ID 1395 = EPOS)
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="1395", MODE="0660", TAG+="uaccess"
```
Then reload:
```bash
sudo udevadm control --reload-rules && sudo udevadm trigger
```

#### Extending RestClient

If you need more data via REST API, you might need to extend `rest_types.py`. Fetch your OpenAPI-YAML from
your own Starface server (first login, then call `https://[yourstarfaceaddress]/yaml`), install
`pip install datamodel-code-generator` and generate the complete API ready for Python:

```bash
datamodel-codegen \
  --input starface-api.yaml \
  --input-file-type openapi \
  --output starface-api.py \
  --output-model-type pydantic_v2.BaseModel \
  --target-python-version 3.12 \
  --base-class pydantic.BaseModel \
  --enum-field-as-literal one \
  --use-field-description \
  --use-subclass-enum \
  --use-standard-collections \
  --use-union-operator \
  --use-annotated \
  --use-schema-description \
  --no-snake-case-field \
  --collapse-root-models \
  --use-double-quotes
```

### Usage

TODO


### License

Copyright (C) 2026 Thomas Runge, tom@truwo.de

Lyperra Client is free software: you can redistribute it and/or modify it under the terms of the
**GNU General Public License as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version** (`GPL-3.0-or-later`).

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without
even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not,
see <https://www.gnu.org/licenses/>. The full license text is included in the file
[`LICENSE`](LICENSE).

Feel free to contribute. Please open an issue or a pull request. By contributing you agree that your
contribution is licensed under the same terms.

#### Third-party components and notices

Lyperra Client is built on third-party software. Each component remains under its own license and
copyright; the notices below are reproduced here as part of this distribution.

**pjsua2 / PJSIP** — <https://github.com/pjsip/pjproject>
Copyright (C) 2008-2024 Teluu Inc. (http://www.teluu.com), Copyright (C) 2003-2008 Benny Prijono.
Licensed under the GNU General Public License version 2 or later, or alternatively under a
commercial license from Teluu Ltd. Lyperra uses it under the "or later" option as GPLv3. It is built
and installed by the user; no PJSIP code is contained in this repository.

**PySide6 / Qt for Python (incl. shiboken6)** — <https://doc.qt.io/qtforpython-6/>
Copyright (C) The Qt Company Ltd. Licensed under the GNU Lesser General Public License version 3
(alternatively GPL-2.0-only, GPL-3.0-only or a commercial Qt license). Used unmodified as an
installed `pip` package and dynamically linked; its sources are available from
<https://download.qt.io/official_releases/QtForPython/>. The LGPLv3 text is the GPLv3 text in
[`LICENSE`](LICENSE) plus the additional permissions of the LGPLv3,
<https://www.gnu.org/licenses/lgpl-3.0.html>.

**slixmpp** — <https://codeberg.org/poezio/slixmpp>
Copyright (c) 2010 Nathanael C. Fritz and contributors. Licensed under the MIT license,
full text: <https://codeberg.org/poezio/slixmpp/src/branch/main/LICENSE>.
Used unmodified. Pulls in **aiodns** (Copyright (C) 2014 Saúl Ibarra Corretgé, MIT) and
**pycares** (Copyright (C) 2012 Saúl Ibarra Corretgé, MIT).

**qasync** — <https://github.com/CabbageDevelopment/qasync>
Copyright (c) 2019 Sam McCormack; Copyright (c) 2018 Gerard Marull-Paretas;
Copyright (c) 2014-2018 Mark Harviston, Arve Knudsen. All rights reserved.
Licensed under the BSD 2-Clause license, full text:
<https://github.com/CabbageDevelopment/qasync/blob/master/LICENSE>. Used unmodified.

**requests** — <https://requests.readthedocs.io/>
Requests, Copyright 2019 Kenneth Reitz. Licensed under the Apache License, Version 2.0;
you may obtain a copy of the license at <http://www.apache.org/licenses/LICENSE-2.0>.
Used unmodified, no changes to its files were made. Its dependencies are shipped under their own
terms: **urllib3** (Copyright (c) 2008-2020 Andrey Petrov and contributors, MIT),
**idna** (Copyright (c) 2013-2026 Kim Davies and contributors, BSD-3-Clause),
**charset-normalizer** (Copyright (c) 2025 TAHRI Ahmed R., MIT) and
**certifi** (Copyright (c) Kenneth Reitz, MPL-2.0; contains Mozilla's CA bundle).

**pydantic** — <https://docs.pydantic.dev/>
Copyright (c) 2017 to present Pydantic Services Inc. and individual contributors.
Licensed under the MIT license, full text:
<https://github.com/pydantic/pydantic/blob/main/LICENSE>. Used unmodified.

**sqlcipher3 / SQLCipher** (optional) — <https://github.com/coleifer/sqlcipher3>
Copyright (c) 2004-2007 Gerhard Häring (zlib-style license);
SQLCipher Copyright (c) 2008-2024 Zetetic LLC (BSD 3-Clause). Only required for importing an
existing encrypted chat history; not distributed with Lyperra.

**Google Material Symbols** (`ui/*.svg`) — <https://fonts.google.com/icons>
"Material Symbols" by Google LLC, licensed under the Apache License, Version 2.0,
<http://www.apache.org/licenses/LICENSE-2.0>. The complete license text is included in
[`LICENSE-material-icons`](LICENSE-material-icons). **Changes made by this project:** some icons
were recoloured, resized and renamed. The icon files remain under Apache-2.0 and are not covered by
this project's GPL; Google trademarks and brand features are not licensed by it.


"STARFACE" is a trademark of STARFACE GmbH. This project is an independent, unofficial client and is
neither affiliated with nor endorsed by STARFACE GmbH.
