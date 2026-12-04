"""
Message translations for the tools (web server, decoder, CLI).

Base language: English. Each entry maps key -> {language_code: text}.
A missing translation falls back to English, a missing key to the key itself.
To add a language: add its code to LANGS and its texts to MESSAGES
(and to the I18N dictionary in tools/web/index.html).
"""

DEFAULT_LANG = "en"
LANGS = {"en": "English", "pl": "Polski"}

MESSAGES = {
    # -= Server / log =-
    "ui_running": {"en": "UI running at {url}", "pl": "UI działa na {url}"},
    "connecting": {"en": "Connecting to {port}", "pl": "Łączenie z {port}"},
    "connected": {"en": "Connected to {port}, firmware {fw}", "pl": "Połączono z {port}, firmware {fw}"},
    "disconnected": {"en": "Disconnected {port}", "pl": "Rozłączono {port}"},
    "conn_lost": {"en": "Connection lost: {err}", "pl": "Utracono połączenie: {err}"},
    "verbose_on": {"en": "USB traffic logging: on", "pl": "Logowanie ruchu USB: włączone"},
    "verbose_off": {"en": "USB traffic logging: off", "pl": "Logowanie ruchu USB: wyłączone"},
    "info": {"en": "Info: SPD {addrs}, DDR5={ddr5}, {size} B", "pl": "Info: SPD {addrs}, DDR5={ddr5}, {size} B"},
    "none": {"en": "none", "pl": "brak"},
    "read_done": {"en": "Read {size} B from {addr} in {sec} s", "pl": "Odczytano {size} B z {addr} w {sec} s"},
    "rswp_state": {"en": "Block protection: {bits}", "pl": "Ochrona bloków: {bits}"},
    "rswp_set_ok": {"en": "Block {block} protection: enabled", "pl": "Ochrona bloku {block}: włączona"},
    "rswp_set_fail": {"en": "Block {block} protection: failed", "pl": "Ochrona bloku {block}: błąd"},
    "rswp_clear_ok": {"en": "Protection cleared from all blocks", "pl": "Ochrona zdjęta ze wszystkich bloków"},
    "rswp_clear_fail": {"en": "Could not clear protection (HSA must be tied to GND – offline mode)", "pl": "Nie udało się zdjąć ochrony (HSA musi być na GND – tryb offline)"},
    "write_start": {"en": "Writing {n} B to {addr}...", "pl": "Zapis {n} B do {addr}..."},
    "write_page": {"en": "Page {i}/{n}", "pl": "Strona {i}/{n}"},
    "write_done": {"en": "Wrote {pages} pages, verification OK", "pl": "Zapisano {pages} stron, weryfikacja OK"},
    "alert_+": {"en": "new device on I2C", "pl": "nowe urządzenie na I2C"},
    "alert_-": {"en": "device removed from I2C", "pl": "urządzenie zniknęło z I2C"},
    "alert_/": {"en": "I2C clock raised", "pl": "zegar I2C w górę"},
    "alert_\\": {"en": "I2C clock lowered", "pl": "zegar I2C w dół"},

    # -= Errors =-
    "err_not_connected": {"en": "Not connected to a device", "pl": "Brak połączenia z urządzeniem"},
    "err_conn_lost": {"en": "Lost connection to the device", "pl": "Utracono połączenie z urządzeniem"},
    "err_no_spd": {"en": "No SPD at 0x50-0x57 (module inserted? 5 V present?)", "pl": "Brak SPD na 0x50-0x57 (kość włożona? zasilanie 5 V?)"},
    "err_regs_ddr5": {"en": "Hub registers exist only on DDR5", "pl": "Rejestry huba są tylko w DDR5"},
    "err_size": {"en": "File has {got} B, but the SPD has {size} B", "pl": "Plik ma {got} B, a SPD ma {size} B"},
    "err_write_page": {"en": "Write failed at offset {off} (block protected by RSWP?)", "pl": "Błąd zapisu na offsecie {off} (blok chroniony RSWP?)"},
    "err_verify": {"en": "Verification after write failed", "pl": "Weryfikacja po zapisie nieudana"},
    "err_handshake": {"en": "Device failed the communication test", "pl": "Urządzenie nie przeszło testu komunikacji"},
    "err_no_response": {"en": "No response", "pl": "Brak odpowiedzi"},
    "err_checksum": {"en": "Bad checksum", "pl": "Błędna suma kontrolna"},
    "err_no_api": {"en": "No such API", "pl": "Nie ma takiego API"},
    "err_origin": {"en": "Request origin not allowed", "pl": "Niedozwolone źródło żądania"},
    "err_port_busy": {"en": "Port {port} is in use – the UI is already running (http://127.0.0.1:{port}) "
                            "or pick another: --port {next}", "pl": "Port {port} jest zajęty – UI już działa (http://127.0.0.1:{port}) "
                            "albo użyj innego: --port {next}"},
    "raw": {"en": "{msg}", "pl": "{msg}"},

    # -= SPD decoder: labels =-
    "d_type": {"en": "Memory type", "pl": "Typ pamięci"},
    "d_rev": {"en": "SPD revision", "pl": "Rewizja SPD"},
    "d_module": {"en": "Module type", "pl": "Typ modułu"},
    "d_dram": {"en": "DRAM chip", "pl": "Kość DRAM"},
    "d_ranks": {"en": "Ranks", "pl": "Rangi"},
    "d_bus": {"en": "Bus", "pl": "Szyna"},
    "d_capacity": {"en": "Capacity (computed)", "pl": "Pojemność (wyliczona)"},
    "d_speed": {"en": "JEDEC speed", "pl": "Prędkość JEDEC"},
    "d_timings": {"en": "Timings (CL-tRCD-tRP-tRAS)", "pl": "Timingi (CL-tRCD-tRP-tRAS)"},
    "d_cl_list": {"en": "Supported CL", "pl": "Obsługiwane CL"},
    "d_tck": {"en": "tCK min", "pl": "tCK min"},
    "d_mod_mfr": {"en": "Module manufacturer", "pl": "Producent modułu"},
    "d_dram_mfr": {"en": "DRAM manufacturer", "pl": "Producent kości DRAM"},
    "d_date": {"en": "Manufacturing date", "pl": "Data produkcji"},
    "d_serial": {"en": "Serial number", "pl": "Numer seryjny"},
    "d_part": {"en": "Part number", "pl": "Part number"},
    "d_crc": {"en": "CRC of bytes 0-509", "pl": "CRC bloku 0-509"},
    "d_profiles": {"en": "OC profiles", "pl": "Profile OC"},
    "d_error": {"en": "Error", "pl": "Błąd"},

    # -= SPD decoder: values =-
    "v_too_short": {"en": "Not enough data to decode", "pl": "Za mało danych do dekodowania"},
    "v_not_ddr5": {"en": "not DDR5 (0x{code:02X})", "pl": "nie DDR5 (0x{code:02X})"},
    "v_other": {"en": "other (0x{code:X})", "pl": "inny (0x{code:X})"},
    "v_unknown_mfr": {"en": "unknown ({code})", "pl": "nieznany ({code})"},
    "v_dies": {"en": ", {n} dies", "pl": ", {n} die"},
    "v_date": {"en": "20{year:02d}, week {week}", "pl": "20{year:02d}, tydzień {week}"},
    "v_empty": {"en": "(empty)", "pl": "(pusty)"},
    "v_ok": {"en": "OK", "pl": "OK"},
    "v_crc_bad": {"en": "ERROR (stored 0x{stored:04X}, computed 0x{calc:04X})", "pl": "BŁĄD (zapisane 0x{stored:04X}, wyliczone 0x{calc:04X})"},
    "v_none": {"en": "none", "pl": "brak"},

    # -= PMIC diagnostics =-
    "pmic_done": {"en": "PMIC 0x{addr}: {verdict}", "pl": "PMIC 0x{addr}: {verdict}"},
    "pwr_en_set": {"en": "PWR_EN (PMIC regulators): {state}", "pl": "PWR_EN (regulatory PMIC): {state}"},
    "err_pwr_en": {"en": "Could not switch PWR_EN – update the firmware (needs runtime PWR_EN control) "
                         "or check PWR_EN_PIN in SpdReaderWriterSettings.h",
                   "pl": "Nie udało się przełączyć PWR_EN – zaktualizuj firmware (wymaga sterowania PWR_EN) "
                         "albo sprawdź PWR_EN_PIN w SpdReaderWriterSettings.h"},
    "pm_verdict": {"en": "Verdict", "pl": "Wynik"},
    "pm_v_absent": {"en": "PMIC does not answer on I2C – dead PMIC, or no 5 V on VIN_BULK",
                    "pl": "PMIC nie odpowiada na I2C – uszkodzony PMIC albo brak 5 V na VIN_BULK"},
    "pm_v_ok": {"en": "Power section OK – all rails in range, no faults",
                "pl": "Zasilanie OK – wszystkie napięcia w normie, brak błędów"},
    "pm_v_off": {"en": "PMIC answers; regulators are off – switch PWR_EN on to test the rails",
                 "pl": "PMIC odpowiada; regulatory wyłączone – włącz PWR_EN, żeby sprawdzić szyny"},
    "pm_v_fault": {"en": "FAULT: {what}", "pl": "USTERKA: {what}"},
    "pm_addr": {"en": "PMIC address", "pl": "Adres PMIC"},
    "pm_pwr_en": {"en": "PWR_EN (regulators)", "pl": "PWR_EN (regulatory)"},
    "pm_on": {"en": "on", "pl": "włączone"},
    "pm_off": {"en": "off", "pl": "wyłączone"},
    "pm_good": {"en": "good", "pl": "OK"},
    "pm_not_good": {"en": "NOT good", "pl": "NIE OK"},
    "pm_active": {"en": "ACTIVE", "pl": "AKTYWNE"},
    "pm_vin_bulk": {"en": "VIN_BULK (5 V input)", "pl": "VIN_BULK (wejście 5 V)"},
    "pm_vout_1v8": {"en": "LDO 1.8 V (SPD hub)", "pl": "LDO 1,8 V (hub SPD)"},
    "pm_vout_1v0": {"en": "LDO 1.0 V", "pl": "LDO 1,0 V"},
    "pm_swa": {"en": "SWA – VDD (1.1 V)", "pl": "SWA – VDD (1,1 V)"},
    "pm_swb": {"en": "SWB – VDDQ (1.1 V)", "pl": "SWB – VDDQ (1,1 V)"},
    "pm_swc": {"en": "SWC – VPP (1.8 V)", "pl": "SWC – VPP (1,8 V)"},
    "pm_swa_pg": {"en": "VDD power good", "pl": "VDD power good"},
    "pm_swb_pg": {"en": "VDDQ power good", "pl": "VDDQ power good"},
    "pm_swc_pg": {"en": "VPP power good", "pl": "VPP power good"},
    "pm_1v8_pg": {"en": "LDO 1.8 V power good", "pl": "LDO 1,8 V power good"},
    "pm_1v0_pg": {"en": "LDO 1.0 V power good", "pl": "LDO 1,0 V power good"},
    "pm_vin_ov": {"en": "VIN_BULK over-voltage", "pl": "Przepięcie VIN_BULK"},
    "pm_crit_temp": {"en": "Critical temperature shutdown", "pl": "Wyłączenie – krytyczna temperatura"},
    "pm_high_temp": {"en": "High temperature warning", "pl": "Ostrzeżenie – wysoka temperatura"},
    "pm_swa_ov": {"en": "VDD over-voltage", "pl": "Przepięcie VDD"},
    "pm_swb_ov": {"en": "VDDQ over-voltage", "pl": "Przepięcie VDDQ"},
    "pm_swc_ov": {"en": "VPP over-voltage", "pl": "Przepięcie VPP"},
    "pm_swa_uv": {"en": "VDD under-voltage", "pl": "Za niskie VDD"},
    "pm_swb_uv": {"en": "VDDQ under-voltage", "pl": "Za niskie VDDQ"},
    "pm_swc_uv": {"en": "VPP under-voltage", "pl": "Za niskie VPP"},
    "pm_swa_ilim": {"en": "VDD current limit (short?)", "pl": "Limit prądu VDD (zwarcie?)"},
    "pm_swb_ilim": {"en": "VDDQ current limit (short?)", "pl": "Limit prądu VDDQ (zwarcie?)"},
    "pm_swc_ilim": {"en": "VPP current limit (short?)", "pl": "Limit prądu VPP (zwarcie?)"},
    "pm_temp": {"en": "PMIC temperature", "pl": "Temperatura PMIC"},
    "pm_last_po": {"en": "Previous power cycle", "pl": "Poprzednie zasilanie"},
    "pm_po_normal": {"en": "normal", "pl": "normalne"},
    "pm_po_buck": {"en": "ended by buck over/under-voltage", "pl": "zakończone przepięciem/podnapięciem regulatora"},
    "pm_po_temp": {"en": "ended by critical temperature", "pl": "zakończone krytyczną temperaturą"},
    "pm_po_vin": {"en": "ended by VIN_BULK over-voltage", "pl": "zakończone przepięciem VIN_BULK"},
    "pm_po_other": {"en": "code {code}", "pl": "kod {code}"},
    "pm_log": {"en": "Error log (persistent)", "pl": "Dziennik błędów (trwały)"},
    "pm_log_buck_ovuv": {"en": "buck OV/UV", "pl": "OV/UV regulatora"},
    "pm_log_vin_ov": {"en": "VIN_BULK OV", "pl": "OV VIN_BULK"},
    "pm_log_crit_temp": {"en": "critical temp.", "pl": "krytyczna temp."},
    "pm_log_swa_pg": {"en": "VDD not good", "pl": "VDD nie OK"},
    "pm_log_swb_pg": {"en": "VDDQ not good", "pl": "VDDQ nie OK"},
    "pm_log_swc_pg": {"en": "VPP not good", "pl": "VPP nie OK"},
    "pm_log_swa_uvlo": {"en": "VDD UVLO", "pl": "VDD UVLO"},
    "pm_log_swb_uvlo": {"en": "VDDQ UVLO", "pl": "VDDQ UVLO"},
    "pm_log_swc_uvlo": {"en": "VPP UVLO", "pl": "VPP UVLO"},
    "pm_log_swa_ov": {"en": "VDD OV", "pl": "VDD OV"},
    "pm_log_swb_ov": {"en": "VDDQ OV", "pl": "VDDQ OV"},
    "pm_log_swc_ov": {"en": "VPP OV", "pl": "VPP OV"},
    "pm_raw": {"en": "Raw registers", "pl": "Rejestry (surowe)"},
}


def norm_lang(lang):
    lang = (lang or "").split(",")[0].split("-")[0].strip().lower()
    return lang if lang in LANGS else DEFAULT_LANG


def t(key, lang=DEFAULT_LANG, **params):
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry[DEFAULT_LANG]
    try:
        return text.format(**params)
    except (KeyError, ValueError, IndexError):
        return text


class Msg(Exception):
    """Exception with a translatable message: key + parameters."""

    def __init__(self, key, **params):
        self.key, self.params = key, params
        super().__init__(t(key, DEFAULT_LANG, **params))

    def text(self, lang):
        return t(self.key, lang, **self.params)
