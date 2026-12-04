# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.1.0] – 2026-12-04

### Added
- PMIC diagnostics (`tools/pmic.py`): PMIC presence, VIN_BULK and LDO voltages, VDD/VDDQ/VPP rail voltages
  from the PMIC ADC, power-good, over-/under-voltage, current-limit and temperature flags, and the persistent
  error log of the previous power cycle. Available in the web UI (“PMIC” section, EN/PL) and the CLI
  (`spd_tool.py <port> pmic [on]`).
- Firmware: runtime PWR_EN control – `PinControl` with pin 2 (Enable / Disable / Get). `PinReset` returns
  PWR_EN to its default (off). This is an extension; the SPD-RW desktop application does not use it.
  No hardware change is needed: PWR_EN was already wired to GP14. Flash the new firmware to use the PMIC test.

### Changed
- Optional current limiter: R6 default changed from 4.7 Ω (≈ 140 mA) to 2.2 Ω (≈ 300 mA), enough for the
  PMIC test with regulators on. Schematic `docs/wiring-protected.*` and READMEs updated.

## [1.0.0] – 2026-12-02

### Added
- First release: RP2040 firmware for DDR5 SPD5118 hubs, local web UI (English / Polski), CLI, DDR5 SPD decoder,
  wiring schematics (basic and with a MOSFET current limiter), SPD dumps, DDR5SPDEditor submodule, CI build
  with a prebuilt `.uf2` attached to releases.

[Unreleased]: https://github.com/scharfi49/spd-rw-rp2040/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/scharfi49/spd-rw-rp2040/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/scharfi49/spd-rw-rp2040/releases/tag/v1.0.0
