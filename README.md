# SPD Reader/Writer – RP2040 (DDR5 UDIMM)

**English** | [Polski](README.pl.md)

A Raspberry Pi Pico (RP2040) port of the [SPD Reader/Writer](https://github.com/1a2m3/SPD-Reader-Writer)
firmware for reading and writing the SPD of DDR5 UDIMM modules, plus a local web UI and a command-line
tool for macOS/Linux/Windows.

The serial protocol is unchanged (firmware version `20231207`), so the Pico also works with the original
SPD-RW desktop application on Windows.

> ⚠️ **Use at your own risk.** Writing a wrong SPD can make a module unusable until it is reprogrammed.
> Always save a backup of the original SPD before writing anything.

## Features
- Firmware for the RP2040 (arduino-pico core), DDR5 SPD5118 hub over I²C.
- Web UI on `http://127.0.0.1:8765` (English / Polski, switchable in the header):
  - port selection and connection to the Pico,
  - module info (DDR5, SPD size, offline mode),
  - SPD read with decoding (capacity, speed, timings, manufacturer, part number, CRC, XMP/EXPO),
    hex view and `.bin` backup,
  - SPD5 hub registers,
  - write protection (RSWP): view, lock blocks, clear protection,
  - writing a `.bin` file to the module (changed pages only + verification),
  - PMIC diagnostics: rail voltages, power-good and fault flags, error log (see [PMIC diagnostics](#pmic-diagnostics)),
  - live log: USB traffic (TX/RX), I²C alerts, errors.
- CLI: `tools/spd_tool.py` (info, dump, regs, pmic, write).
- SPD editing with [DDR5SPDEditor](https://github.com/edlf/DDR5SPDEditor) (git submodule).

## Repository layout
| Path | Contents |
|---|---|
| `SpdReaderWriterRP2040/` | Arduino sketch (firmware) and `SpdReaderWriterSettings.h` (pins) |
| `tools/web_ui.py`, `tools/web/` | Local web UI (Python standard library + pyserial) |
| `tools/spd_tool.py` | Serial protocol client and CLI |
| `tools/spd_decode.py` | DDR5 SPD decoder (JESD400-5) |
| `tools/pmic.py` | DDR5 PMIC diagnostics (JEDEC PMIC register map) |
| `tools/i18n.py` | Message translations (English base, Polish) |
| `external/DDR5SPDEditor/` | DDR5 SPD/XMP/EXPO editor (submodule) |
| `spd-dumps/` | SPD images sorted by retail module ([list](spd-dumps/README.md)) |
| `docs/` | Wiring schematics (PNG + SVG source) |
| `CHANGELOG.md` | Release notes |

## What you need
| Qty | Part |
|---|---|
| 1 | Raspberry Pi Pico (RP2040) + USB cable with data lines |
| 1 | DDR5 UDIMM slot (288-pin), or a DDR5 slot tester / adapter board you can solder to |
| 2 | 2.2 kΩ resistor (I²C pull-ups R1, R2) |
| 1 | 1 kΩ resistor (R3, PWR_EN) |
| 1 | 100 kΩ resistor (R4, PWR_EN pull-down) |
| 1 | 10 µF capacitor (C1) |
| 1 | 100 nF capacitor (C2) |
| – | Optional current limiter: see [short-circuit protection](#optional-short-circuit-protection) |

## Getting the code
```
git clone --recurse-submodules <repository-url>
cd spd-rw-rp2040
```
Already cloned without submodules? Run `git submodule update --init`.

## Wiring
![Wiring: Raspberry Pi Pico to DDR5 UDIMM slot](docs/wiring.png)

| DDR5 slot | Pico |
|---|---|
| 1, 145, 146 VIN_BULK | VBUS (pin 40) + 10 µF and 100 nF to GND |
| 5 HSDA | GP4, 2.2k pull-up to 3V3 (pin 36) |
| 4 HSCL | GP5, 2.2k pull-up to 3V3 |
| 151 PWR_EN | GP14 through 1k, 100k to GND |
| 148 HSA | GND (offline mode = write protection can be cleared) |
| VSS (6, 8, 150, 153…) | GND |
| 147 PWR_GOOD | not connected |

Insert or remove the module only with USB unplugged. Pin settings are in
`SpdReaderWriterRP2040/SpdReaderWriterSettings.h`.

### Optional: short-circuit protection
For those who want it: a simple current limiter made of a P-MOSFET and a PNP transistor between VBUS and
VIN_BULK. When the current through R6 exceeds ≈ 0.65 V / R6 (≈ 300 mA with 2.2 Ω), Q2 turns on and throttles
Q1, so a shorted module cannot pull the full USB current. The green LED D1 goes dark on a short.
The firmware needs no changes.

| Part | Value | Notes |
|---|---|---|
| Q1 | AO3401A (P-MOSFET, SOT-23) | any logic-level P-MOSFET, V<sub>DS</sub> ≥ 20 V, I<sub>D</sub> ≥ 1 A |
| Q2 | BC857 (PNP, SOT-23) | or BC557 / 2N3906 |
| R6 | 2.2 Ω, 0.5 W | sets the limit: I ≈ 0.65 V / R6 (≈ 300 mA) – enough for the PMIC test with regulators on; 4.7 Ω ≈ 140 mA for SPD access only |
| R7 | 10k | keeps Q1 on |
| D1 + R5 | LED + 1k | “5V OK” indicator, optional |

It is a limiter, not an electronic fuse: during a short Q1 dissipates ≈ 1.3 W and a SOT-23 part gets hot
within seconds, so unplug USB as soon as D1 goes dark (or use a larger P-MOSFET, e.g. AO4407A in SO-8).
Alternatives: a current-limited power switch IC (e.g. AP2553) or a 0.5 A PTC fuse.

![Wiring with short-circuit protection](docs/wiring-protected.png)

## SPD images
Ready SPD images sorted by retail module are in [`spd-dumps/`](spd-dumps/README.md), e.g. Samsung 32 GB DDR5-4800
2Rx8 (original dump) and Samsung 16 GB DDR5-4800 1Rx8 (derived, not yet tested on hardware).

## Flashing the firmware
**Prebuilt:** download `SpdReaderWriterRP2040.uf2` from the latest GitHub Actions build (or a release),
hold **BOOTSEL** while plugging in the Pico and copy the file to the `RPI-RP2` drive.

**Arduino IDE:**
1. Preferences → Additional boards manager URLs:
   `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json`
2. Boards Manager → install “Raspberry Pi Pico/RP2040”.
3. Board: Raspberry Pi Pico, USB Stack: Pico SDK.
4. Open `SpdReaderWriterRP2040/SpdReaderWriterRP2040.ino` and upload
   (first time: hold BOOTSEL while plugging in USB).

**arduino-cli:**
```
arduino-cli core update-index --additional-urls https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
arduino-cli core install rp2040:rp2040 --additional-urls https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
arduino-cli compile --fqbn rp2040:rp2040:rpipico --output-dir build SpdReaderWriterRP2040
cp build/SpdReaderWriterRP2040.ino.uf2 /Volumes/RPI-RP2/
```
The last line is for macOS; on Linux/Windows copy the `.uf2` to the `RPI-RP2` drive in the file manager.

After flashing, the Pico shows up as a USB serial port: `/dev/cu.usbmodem…` (macOS), `/dev/ttyACM0` (Linux)
or `COMx` (Windows). On Linux add yourself to the `dialout` group (`sudo usermod -aG dialout $USER`, then log in
again) to access the port without root.

## Tools setup
Requires Python 3.9 or newer.
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
On Windows use `py -m venv .venv` and `.venv\Scripts\python` instead of `.venv/bin/python` in all commands below.

## Web UI
```
.venv/bin/python tools/web_ui.py            # http://127.0.0.1:8765
.venv/bin/python tools/web_ui.py --port 9000
```
The server listens on `127.0.0.1` only. The language is picked from the browser and can be changed in the
header; the choice is remembered.

## Command line
Replace `/dev/cu.usbmodem1101` with your port (see [Flashing the firmware](#flashing-the-firmware)).
```
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 info
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 dump module.bin
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 regs
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 pmic
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 pmic on
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 write module.bin
.venv/bin/python tools/spd_decode.py module.bin [en|pl]
```

## PMIC diagnostics
The programmer cannot test the DRAM chips (that needs a memory controller – use MemTest86 in a PC),
but it can check the module's power section, the most common DDR5 failure:
- **Read** (`pmic`): PMIC answers on I²C, VIN_BULK, the 1.8 V / 1.0 V LDOs, temperature,
  and the persistent error log of the previous power cycle. Regulators stay off.
- **Test with regulators on** (`pmic on`): sets PWR_EN high for about a second, measures
  VDD (SWA), VDDQ (SWB) and VPP (SWC) with the PMIC's ADC, reads power-good, over-/under-voltage
  and current-limit flags, then switches PWR_EN off again. A current-limit or under-voltage flag
  usually means a shorted rail (capacitor or DRAM chip).

PWR_EN is driven by GP14 through R3. With the regulators on the module draws more current from USB – the optional
current limiter with R6 = 2.2 Ω (≈ 300 mA) allows it; with a smaller limit (e.g. 4.7 Ω) bridge R6 for the test.
Register layout follows the JEDEC client PMIC map (checked against a public FP9968 datasheet); the ADC is read
through R30/R31, which may be written in secure mode.

## Editing SPD (DDR5SPDEditor)
```
git submodule update --init
brew install qt cmake
cmake -S external/DDR5SPDEditor -B external/DDR5SPDEditor/build -DCMAKE_PREFIX_PATH="$(brew --prefix qt)"
cmake --build external/DDR5SPDEditor/build
open external/DDR5SPDEditor/build/DDR5SPDEditor.app
```
The commands above are for macOS (Homebrew). On Linux/Windows install Qt 6 and CMake and follow the
[DDR5SPDEditor README](https://github.com/edlf/DDR5SPDEditor#building).

Workflow: read in the web UI → **Save .bin**, edit in DDR5SPDEditor, then write it back in the web UI.
Only write files with a valid CRC (the UI shows “CRC of bytes 0-509”).

## Adding a language
1. Add the language code to `LANGS` and its texts to `MESSAGES` in `tools/i18n.py`.
2. Add the same code to the `I18N` dictionary in `tools/web/index.html`.
3. Add `README.<code>.md` and link it at the top of the READMEs.

## Credits and thanks
This project stands on the work of others – thank you!

- **[1a2m3](https://github.com/1a2m3)** – author of [SPD-Reader-Writer](https://github.com/1a2m3/SPD-Reader-Writer):
  the original Arduino firmware, serial protocol and the SPD-RW desktop application this port is based on.
- **[edlf](https://github.com/edlf)** – author of [DDR5SPDEditor](https://github.com/edlf/DDR5SPDEditor),
  the DDR5 SPD/XMP/EXPO editor included as a submodule, and its contributors.

RP2040 port, web UI and tools: **Patryk Glądys**.

## License
[GPL-3.0](LICENSE)
