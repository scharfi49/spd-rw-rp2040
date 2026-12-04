"""
DDR5 client PMIC diagnostics (JEDEC PMIC5100-class register map, JESD301).

Register layout taken from a public datasheet of a JEDEC-compatible client
PMIC (Fitipower FP9968). Other vendors' PMICs (Richtek, Renesas, MPS, ...)
use the same JEDEC registers for everything read here.

The PMIC sits on the host bus next to the SPD hub, at 0x48 | (hub address & 7).
Its I2C interface works as soon as VIN_BULK (5 V) is present; the buck
regulators (SWA = VDD, SWB = VDDQ, SWC = VPP) start only when PWR_EN is high.

Only R30 (ADC control) is written: it is outside the host region that is
locked in secure mode, and it is restored to 0 afterwards.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import DEFAULT_LANG, t  # noqa: E402

PMIC_BASE = 0x48
STATUS_REGS = (0x04, 0x05, 0x06, 0x08, 0x09, 0x0A, 0x0B, 0x33)

# ADC inputs (R30[6:3]): key, select code, LSB in mV, expected range in V
# when the regulators are on (None = always expected).
ADC_INPUTS = (
    ("vin_bulk", 0b0101, 70, (4.25, 5.6)),
    ("vout_1v8", 0b1000, 15, (1.70, 1.90)),
    ("vout_1v0", 0b1001, 15, (0.93, 1.07)),
    ("swa", 0b0000, 15, (1.00, 1.50)),   # VDD
    ("swb", 0b0010, 15, (1.00, 1.50)),   # VDDQ
    ("swc", 0b0011, 15, (1.70, 2.00)),   # VPP
)
BUCKS = {"swa", "swb", "swc"}

# Status bits: (register, bit, key). For R08/R09/R33 power good bits 1 = NOT good.
ERROR_LOG_BITS = (
    (0x04, 6, "pm_log_buck_ovuv"),
    (0x04, 5, "pm_log_vin_ov"),
    (0x04, 4, "pm_log_crit_temp"),
    (0x05, 6, "pm_log_swa_pg"),
    (0x05, 4, "pm_log_swb_pg"),
    (0x05, 3, "pm_log_swc_pg"),
    (0x06, 7, "pm_log_swa_uvlo"),
    (0x06, 5, "pm_log_swb_uvlo"),
    (0x06, 4, "pm_log_swc_uvlo"),
    (0x06, 3, "pm_log_swa_ov"),
    (0x06, 1, "pm_log_swb_ov"),
    (0x06, 0, "pm_log_swc_ov"),
)
LIVE_BITS = (
    (0x08, 5, "pm_swa_pg"),
    (0x08, 3, "pm_swb_pg"),
    (0x08, 2, "pm_swc_pg"),
    (0x09, 5, "pm_1v8_pg"),
    (0x33, 2, "pm_1v0_pg"),
    (0x08, 0, "pm_vin_ov"),
    (0x08, 6, "pm_crit_temp"),
    (0x09, 7, "pm_high_temp"),
    (0x0A, 7, "pm_swa_ov"),
    (0x0A, 5, "pm_swb_ov"),
    (0x0A, 4, "pm_swc_ov"),
    (0x0B, 3, "pm_swa_uv"),
    (0x0B, 1, "pm_swb_uv"),
    (0x0B, 0, "pm_swc_uv"),
    (0x0B, 7, "pm_swa_ilim"),
    (0x0B, 5, "pm_swb_ilim"),
    (0x0B, 4, "pm_swc_ilim"),
)
# Bits that only make sense while the regulators run
NEEDS_VR = {"pm_swa_pg", "pm_swb_pg", "pm_swc_pg", "pm_swa_uv", "pm_swb_uv", "pm_swc_uv",
            "pm_swa_ilim", "pm_swb_ilim", "pm_swc_ilim"}
LAST_POWER_ON = {0b000: "pm_po_normal", 0b010: "pm_po_buck", 0b011: "pm_po_temp", 0b100: "pm_po_vin"}
TEMPS = ("< 85", "85", "95", "105", "115", "125", "135", "> 140")


def pmic_addr(hub_addr):
    return PMIC_BASE | (hub_addr & 0x07)


def read_regs(dev, addr):
    return {r: dev.read(addr, r, 1)[0] for r in STATUS_REGS}


def read_adc(dev, addr):
    """Measures every ADC input; returns {key: volts or None}."""
    out = {}
    try:
        for key, sel, lsb, _ in ADC_INPUTS:
            dev.write_byte(addr, 0x30, 0x80 | sel << 3)
            time.sleep(0.02)
            raw = dev.read(addr, 0x31, 1)[0]
            out[key] = raw * lsb / 1000 if raw else None
    finally:
        dev.write_byte(addr, 0x30, 0x00)
    return out


def measure(dev, hub_addr):
    """Raw PMIC state: {"addr", "present", "pwr_en", "regs", "adc"}."""
    addr = pmic_addr(hub_addr)
    res = {"addr": addr, "present": dev.probe(addr), "pwr_en": dev.pwr_en()}
    if res["present"]:
        res["regs"] = read_regs(dev, addr)
        res["adc"] = read_adc(dev, addr)
    return res


def decode(m, lang=DEFAULT_LANG):
    """Turns measure() output into fields {key, label, value, status} plus a verdict."""
    out = []

    def add(key, value, status=None, label=None):
        out.append({"key": key, "label": label or t(key, lang), "value": value, "status": status})

    add("pm_addr", f"0x{m['addr']:02X}")
    if not m["present"]:
        add("pm_verdict", t("pm_v_absent", lang), "bad")
        return out
    vr_on = bool(m["pwr_en"])
    add("pm_pwr_en", t("pm_on" if vr_on else "pm_off", lang))

    regs, adc = m["regs"], m["adc"]
    problems = []

    # ADC voltages
    for key, _, _, (lo, hi) in ADC_INPUTS:
        v = adc.get(key)
        if key in BUCKS and not vr_on:
            add("pm_" + key, f"{v:.3f} V" if v else "0 V")
            continue
        if v is None:
            add("pm_" + key, "?", "bad")
            problems.append(t("pm_" + key, lang))
        elif lo <= v <= hi:
            add("pm_" + key, f"{v:.3f} V", "ok")
        else:
            add("pm_" + key, f"{v:.3f} V", "bad")
            problems.append(t("pm_" + key, lang))

    # Live status
    for reg, bit, key in LIVE_BITS:
        if key in NEEDS_VR and not vr_on:
            continue
        flagged = bool(regs[reg] >> bit & 1)
        if key.endswith("_pg"):
            add(key, t("pm_not_good" if flagged else "pm_good", lang), "bad" if flagged else "ok")
        elif flagged:
            add(key, t("pm_active", lang), "bad")
        if flagged:
            problems.append(t(key, lang))
    add("pm_temp", f"{TEMPS[regs[0x33] >> 5]} °C", "bad" if regs[0x33] >> 5 >= 3 else None)

    # Error log from the previous power cycle
    last = regs[0x05] & 0x07
    add("pm_last_po", t(LAST_POWER_ON.get(last, "pm_po_other"), lang, code=last),
        "ok" if last == 0 else "bad")
    logged = [t(key, lang) for reg, bit, key in ERROR_LOG_BITS if regs[reg] >> bit & 1]
    add("pm_log", ", ".join(logged) or t("v_none", lang), "bad" if logged else "ok")

    add("pm_raw", " ".join(f"R{r:02X}={v:02X}" for r, v in regs.items()))

    if problems:
        add("pm_verdict", t("pm_v_fault", lang, what=", ".join(problems)), "bad")
    elif vr_on:
        add("pm_verdict", t("pm_v_ok", lang), "ok")
    else:
        add("pm_verdict", t("pm_v_off", lang))
    out.insert(0, out.pop())  # verdict first
    return out
