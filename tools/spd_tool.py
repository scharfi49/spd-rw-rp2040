#!/usr/bin/env python3
"""
Simple SPD Reader/Writer (RP2040) client for macOS/Linux/Windows.
Speaks the same protocol as the SPD-RW app from 1a2m3/SPD-Reader-Writer.

Requires: pip install pyserial

Examples:
  python3 spd_tool.py /dev/cu.usbmodem1101 info
  python3 spd_tool.py /dev/cu.usbmodem1101 dump module.bin
  python3 spd_tool.py /dev/cu.usbmodem1101 regs
  python3 spd_tool.py /dev/cu.usbmodem1101 pmic          (PMIC status, regulators as they are)
  python3 spd_tool.py /dev/cu.usbmodem1101 pmic on       (switch PWR_EN on, measure, switch off)
  python3 spd_tool.py /dev/cu.usbmodem1101 write module.bin      (careful!)
"""
import os
import sys
import time

import serial

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import Msg  # noqa: E402

# Commands (Command enum in the firmware)
GET, DISABLE, ENABLE = 0xFF, 0, 1
READ_BYTE, WRITE_BYTE, WRITE_PAGE = 2, 3, 4
DDR5_DETECT, SPD5_HUB_REG, SIZE, SCAN_BUS = 7, 8, 9, 10
PROBE_ADDRESS, PIN_CONTROL = 12, 13
RSWP, RSWP_REPORT, VERSION, TEST = 15, 17, 18, 19

SIZES = {0: 0, 1: 256, 2: 512, 3: 1024}
PIN_PWR_EN = 2  # PinControl pin number of PWR_EN (RP2040 firmware extension)


class SpdError(Msg):
    """Logical SPD operation error (e.g. protected block), not a lost connection."""


class SpdRw:
    def __init__(self, port, on_io=None):
        # on_io(direction, bytes) - optional traffic hook ("TX", "RX", "ALERT")
        self.on_io = on_io
        self.sp = serial.Serial(port, 115200, timeout=2)
        try:
            self.sp.dtr = True  # firmware waits for DTR
        except OSError:
            pass  # port without a DTR line (e.g. virtual) - pyserial sets DTR on open anyway
        time.sleep(0.5)
        self.sp.reset_input_buffer()  # drop the "ready" message and alerts
        if self.cmd([TEST]) != b"\x01":
            self.sp.close()
            raise SpdError("err_handshake")

    def _log(self, direction, data):
        if self.on_io:
            self.on_io(direction, bytes(data))

    def cmd(self, data, payload=b""):
        out = bytes(data) + payload
        self._log("TX", out)
        self.sp.write(out)
        while True:
            head = self.sp.read(1)
            if not head:
                raise TimeoutError(Msg("err_no_response").text("en"))
            if head == b"@":  # alert (bus change)
                self._log("ALERT", self.sp.read(1))
                continue
            if head != b"&":
                continue
            length = self.sp.read(1)[0]
            body = self.sp.read(length)
            checksum = self.sp.read(1)[0]
            self._log("RX", body)
            if sum(body) & 0xFF != checksum:
                raise IOError(Msg("err_checksum").text("en"))
            return body

    def version(self):
        return int.from_bytes(self.cmd([VERSION]), "little")

    def scan(self):
        mask = self.cmd([SCAN_BUS])[0]
        return [0x50 + i for i in range(8) if mask >> i & 1]

    def size(self, addr):
        return SIZES.get(self.cmd([SIZE, addr])[0], 0)

    def read(self, addr, offset, length):
        return self.cmd([READ_BYTE, addr, offset >> 8, offset & 0xFF, length])

    def dump(self, addr, size):
        data = bytearray()
        for off in range(0, size, 32):
            data += self.read(addr, off, min(32, size - off))
        return bytes(data)

    def write_byte(self, addr, offset, value):
        return self.cmd([WRITE_BYTE, addr, offset >> 8, offset & 0xFF, value]) == b"\x01"

    def probe(self, addr):
        return self.cmd([PROBE_ADDRESS, addr]) == b"\x01"

    def pwr_en(self, state=None):
        """Returns the PWR_EN state; with state=True/False switches it first."""
        if state is not None:
            self.cmd([PIN_CONTROL, PIN_PWR_EN, ENABLE if state else DISABLE])
        return self.cmd([PIN_CONTROL, PIN_PWR_EN, GET]) == b"\x01"

    def write_page(self, addr, offset, chunk):
        hdr = [WRITE_PAGE, addr, offset >> 8, offset & 0xFF, len(chunk)]
        return self.cmd(hdr, bytes(chunk)) == b"\x01"

    def hub_reg(self, addr, reg):
        return self.cmd([SPD5_HUB_REG, addr, reg, GET])[0]

    def is_ddr5(self, addr):
        return self.cmd([DDR5_DETECT, addr])[0] == 1

    def rswp_report(self):
        return self.cmd([RSWP_REPORT])[0]

    def rswp_get(self, addr, block):
        return self.cmd([RSWP, addr, block, GET])[0] != 0

    def rswp_set(self, addr, block):
        return self.cmd([RSWP, addr, block, ENABLE])[0] == 1

    def rswp_clear(self, addr):
        return self.cmd([RSWP, addr, 0, DISABLE])[0] == 1

    def write(self, addr, data, progress=None):
        """Writes only the changed 16-byte pages, then verifies."""
        size = len(data)
        current = self.dump(addr, size)
        changed = [off for off in range(0, size, 16)
                   if data[off:off + 16] != current[off:off + 16]]
        for i, off in enumerate(changed):
            if not self.write_page(addr, off, data[off:off + 16]):
                raise SpdError("err_write_page", off=f"0x{off:03X}")
            if progress:
                progress(i + 1, len(changed))
        if self.dump(addr, size) != data:
            raise SpdError("err_verify")
        return len(changed)

    def close(self):
        self.sp.close()


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    try:
        dev = SpdRw(sys.argv[1])
    except SpdError as e:
        sys.exit(str(e))
    action = sys.argv[2]

    addrs = dev.scan()
    if not addrs:
        sys.exit(str(Msg("err_no_spd")))
    addr = addrs[0]

    if action == "info":
        print(f"Firmware: {dev.version()}")
        print("SPD addresses:", ", ".join(f"0x{a:02X}" for a in addrs))
        print(f"DDR5: {'yes' if dev.is_ddr5(addr) else 'no'}")
        print(f"SPD size: {dev.size(addr)} B")
        print(f"RSWP (bitmask): 0x{dev.rswp_report():02X}  (0x20 = DDR5 offline mode)")

    elif action == "dump":
        out = sys.argv[3] if len(sys.argv) > 3 else "spd.bin"
        size = dev.size(addr) or 1024
        data = dev.dump(addr, size)
        with open(out, "wb") as f:
            f.write(data)
        print(f"Saved {len(data)} B from 0x{addr:02X} to {out}")
        print(data[:16].hex(" "))

    elif action == "regs":
        names = {0x00: "MR0 type", 0x01: "MR1 type", 0x0B: "MR11 page",
                 0x0C: "MR12 WP 0-7", 0x0D: "MR13 WP 8-15", 0x30: "MR48 status"}
        for reg, name in names.items():
            print(f"{name:14s} = 0x{dev.hub_reg(addr, reg):02X}")

    elif action == "pmic":
        import pmic
        turn_on = len(sys.argv) > 3 and sys.argv[3] == "on"
        if turn_on:
            dev.pwr_en(True)
            time.sleep(0.3)  # regulator soft start
        try:
            m = pmic.measure(dev, addr)
        finally:
            if turn_on:
                dev.pwr_en(False)
        for f in pmic.decode(m):
            print(f"{f['label']}: {f['value']}")

    elif action == "write":
        src = sys.argv[3]
        data = open(src, "rb").read()
        size = dev.size(addr)
        if len(data) != size:
            sys.exit(str(Msg("err_size", got=len(data), size=size)))
        try:
            pages = dev.write(addr, data)
        except SpdError as e:
            sys.exit(str(e))
        print(str(Msg("write_done", pages=pages)))

    else:
        sys.exit(f"Unknown action: {action}")


if __name__ == "__main__":
    main()
