"""
Basic DDR5 SPD decoding (JESD400-5).

Results are informational: capacity and CL are computed, not read directly.
decode() returns a list of fields: {"key", "label", "value", "status"},
where status is "ok", "bad" or None (used by the UI for colouring).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import DEFAULT_LANG, t  # noqa: E402

# JEDEC JEP106: (bank, code) -> name. Bank = number of continuation bytes + 1.
MANUFACTURERS = {
    (1, 0xCE): "Samsung",
    (1, 0xAD): "SK hynix",
    (1, 0x2C): "Micron",
    (2, 0x98): "Kingston",
    (3, 0x9E): "Corsair",
    (5, 0xCD): "G.Skill",
    (5, 0xCB): "ADATA",
    (5, 0xEF): "Team Group",
    (6, 0x9B): "Crucial",
}

MODULE_TYPES = {1: "RDIMM", 2: "UDIMM", 3: "SODIMM", 4: "LRDIMM"}
DENSITY_GBIT = {1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48, 8: 64}
DIES = {0: 1, 2: 2, 3: 4, 4: 8, 5: 16}
IO_WIDTH = {0: 4, 1: 8, 2: 16, 3: 32}
BUS_WIDTH = {0: 8, 1: 16, 2: 32, 3: 64}


def crc16(data):
    """CRC-16 (poly 0x1021, init 0), as used by DDR4/DDR5 SPD."""
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def manufacturer(b0, b1, lang=DEFAULT_LANG):
    bank = (b0 & 0x7F) + 1
    name = MANUFACTURERS.get((bank, b1))
    code = f"{b0:02X}{b1:02X}"
    return f"{name} ({code})" if name else t("v_unknown_mfr", lang, code=code)


def bcd(v):
    return (v >> 4) * 10 + (v & 0x0F)


def u16(d, off):
    return d[off] | d[off + 1] << 8


def clocks(t_ps, tck_ps):
    """Number of clock cycles, rounded as in JEDEC (0.3% tolerance)."""
    if not tck_ps:
        return None
    return -(-(t_ps * 997 // tck_ps) // 1000)


def supported_cl(d):
    """CAS latencies from bytes 24-28 (bit 0 = CL20, step 2)."""
    mask = int.from_bytes(bytes(d[24:29]), "little")
    return [20 + 2 * i for i in range(40) if mask >> i & 1]


def decode(d, lang=DEFAULT_LANG):
    out = []

    def add(key, value, status=None):
        out.append({"key": key, "label": t("d_" + key, lang), "value": value, "status": status})

    if len(d) < 512:
        add("error", t("v_too_short", lang), "bad")
        return out

    if d[2] != 0x12:
        add("type", t("v_not_ddr5", lang, code=d[2]), "bad")
        return out
    add("type", "DDR5")
    add("rev", f"{d[1] >> 4}.{d[1] & 0x0F}")
    add("module", MODULE_TYPES.get(d[3] & 0x0F) or t("v_other", lang, code=d[3] & 0x0F))

    density = DENSITY_GBIT.get(d[4] & 0x1F)
    dies = DIES.get(d[4] >> 5, 1)
    io = IO_WIDTH.get(d[6] >> 5)
    ranks = ((d[234] >> 3) & 0x07) + 1
    bus = BUS_WIDTH.get(d[235] & 0x07)
    subch = ((d[235] >> 5) & 0x03) + 1
    ecc = (d[235] >> 3) & 0x03

    if density and io:
        add("dram", f"{density} Gbit x{io}" + (t("v_dies", lang, n=dies) if dies > 1 else ""))
    else:
        add("dram", "?")
    add("ranks", ranks)
    add("bus", f"{subch} x {bus} bit" + (" + ECC" if ecc else "") if bus else "?")
    if density and io and bus:
        gb = subch * (bus // io) * ranks * density * dies / 8
        add("capacity", f"{gb:g} GB")

    tck = u16(d, 20)
    if tck:
        mts = round(2_000_000 / tck / 100) * 100
        add("speed", f"DDR5-{mts}")
        taa, trcd, trp, tras = u16(d, 30), u16(d, 32), u16(d, 34), u16(d, 36)
        # CL must be one of the supported values (DDR5 CL is always even)
        cls = supported_cl(d)
        cl = clocks(taa, tck)
        cl = next((c for c in cls if c >= cl), cl)
        add("timings", "-".join(str(v) for v in
                                (cl, clocks(trcd, tck), clocks(trp, tck), clocks(tras, tck))))
        if cls:
            add("cl_list", ", ".join(map(str, cls)))
        add("tck", f"{tck} ps")

    add("mod_mfr", manufacturer(d[512], d[513], lang))
    add("dram_mfr", manufacturer(d[552], d[553], lang))
    if d[515] or d[516]:
        add("date", t("v_date", lang, year=bcd(d[515]), week=bcd(d[516])))
    add("serial", d[517:521].hex().upper())
    part = bytes(d[521:551]).decode("ascii", "replace").strip(" \x00\xff")
    add("part", part or t("v_empty", lang))

    crc_calc, crc_read = crc16(d[0:510]), u16(d, 510)
    if crc_calc == crc_read:
        add("crc", t("v_ok", lang), "ok")
    else:
        add("crc", t("v_crc_bad", lang, stored=crc_read, calc=crc_calc), "bad")

    if len(d) >= 1024:
        profiles = []
        if d[0x280] == 0x0C and d[0x281] == 0x4A:
            profiles.append("XMP 3.0")
        if bytes(d[0x340:0x344]) == b"EXPO":
            profiles.append("AMD EXPO")
        add("profiles", ", ".join(profiles) or t("v_none", lang))

    return out


if __name__ == "__main__":
    # python3 spd_decode.py dump.bin [en|pl]
    data = open(sys.argv[1], "rb").read()
    for f in decode(data, sys.argv[2] if len(sys.argv) > 2 else DEFAULT_LANG):
        print(f"{f['label']}: {f['value']}")
