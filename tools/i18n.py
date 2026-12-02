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
