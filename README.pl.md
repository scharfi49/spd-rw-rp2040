# SPD Reader/Writer – RP2040 (DDR5 UDIMM)

[English](README.md) | **Polski**

Port firmware [SPD Reader/Writer](https://github.com/1a2m3/SPD-Reader-Writer) na Raspberry Pi Pico (RP2040)
do odczytu i zapisu SPD modułów DDR5 UDIMM, a do tego lokalny interfejs WWW i narzędzie wiersza poleceń
dla macOS/Linux/Windows.

Protokół szeregowy jest bez zmian (firmware `20231207`), więc Pico działa też z oryginalnym programem
SPD-RW na Windows.

> ⚠️ **Na własne ryzyko.** Błędny wsad SPD może unieruchomić moduł do czasu ponownego zaprogramowania.
> Przed każdym zapisem zrób kopię oryginalnego SPD.

## Funkcje
- Firmware na RP2040 (rdzeń arduino-pico), hub DDR5 SPD5118 po I²C.
- Interfejs WWW na `http://127.0.0.1:8765` (English / Polski, przełącznik w nagłówku):
  - wybór portu i połączenie z Pico,
  - informacje o module (DDR5, rozmiar SPD, tryb offline),
  - odczyt SPD z dekodowaniem (pojemność, prędkość, timingi, producent, part number, CRC, XMP/EXPO),
    podgląd hex i kopia do `.bin`,
  - rejestry huba SPD5,
  - ochrona zapisu (RSWP): podgląd, blokowanie bloków, zdejmowanie ochrony,
  - zapis pliku `.bin` do kości (tylko zmienione strony + weryfikacja),
  - diagnostyka PMIC: napięcia szyn, flagi power-good i błędów, dziennik błędów (patrz [Diagnostyka PMIC](#diagnostyka-pmic)),
  - log na żywo: ruch USB (TX/RX), alerty I²C, błędy.
- CLI: `tools/spd_tool.py` (info, dump, regs, pmic, write).
- Edycja SPD w [DDR5SPDEditor](https://github.com/edlf/DDR5SPDEditor) (submoduł git).

## Struktura repozytorium
| Ścieżka | Zawartość |
|---|---|
| `SpdReaderWriterRP2040/` | Szkic Arduino (firmware) i `SpdReaderWriterSettings.h` (piny) |
| `tools/web_ui.py`, `tools/web/` | Lokalny interfejs WWW (biblioteka standardowa Pythona + pyserial) |
| `tools/spd_tool.py` | Klient protokołu i CLI |
| `tools/spd_decode.py` | Dekoder DDR5 SPD (JESD400-5) |
| `tools/pmic.py` | Diagnostyka PMIC DDR5 (mapa rejestrów PMIC JEDEC) |
| `tools/i18n.py` | Tłumaczenia komunikatów (bazowo angielski, polski) |
| `external/DDR5SPDEditor/` | Edytor DDR5 SPD/XMP/EXPO (submoduł) |
| `spd-dumps/` | Wsady SPD według modułów ze sprzedaży ([lista](spd-dumps/README.md)) |
| `docs/` | Schematy połączeń (PNG + źródło SVG) |
| `CHANGELOG.md` | Historia zmian (po angielsku) |

## Potrzebne elementy
| Ilość | Element |
|---|---|
| 1 | Raspberry Pi Pico (RP2040) + kabel USB z liniami danych |
| 1 | Gniazdo DDR5 UDIMM (288 pin) albo tester / przejściówka DDR5, do której można się dolutować |
| 2 | Rezystor 2,2 kΩ (pull-upy I²C R1, R2) |
| 1 | Rezystor 1 kΩ (R3, PWR_EN) |
| 1 | Rezystor 100 kΩ (R4, ściąganie PWR_EN do GND) |
| 1 | Kondensator 10 µF (C1) |
| 1 | Kondensator 100 nF (C2) |
| – | Opcjonalny ogranicznik prądu: patrz [zabezpieczenie przeciwzwarciowe](#opcjonalnie-zabezpieczenie-przeciwzwarciowe) |

## Pobranie kodu
```
git clone --recurse-submodules <adres-repozytorium>
cd spd-rw-rp2040
```
Sklonowane bez submodułów? Uruchom `git submodule update --init`.

## Połączenia
![Schemat: Raspberry Pi Pico – gniazdo DDR5 UDIMM](docs/wiring.png)

| Gniazdo DDR5 | Pico |
|---|---|
| 1, 145, 146 VIN_BULK | VBUS (pin 40) + 10 µF i 100 nF do GND |
| 5 HSDA | GP4, pull-up 2,2k do 3V3 (pin 36) |
| 4 HSCL | GP5, pull-up 2,2k do 3V3 |
| 151 PWR_EN | GP14 przez 1k, 100k do GND |
| 148 HSA | GND (tryb offline = można zdjąć blokadę zapisu) |
| VSS (6, 8, 150, 153…) | GND |
| 147 PWR_GOOD | niepodłączony |

Kość wkładaj i wyjmuj tylko przy odłączonym USB. Ustawienia pinów są w
`SpdReaderWriterRP2040/SpdReaderWriterSettings.h`.

### Opcjonalnie: zabezpieczenie przeciwzwarciowe
Dla chętnych: prosty ogranicznik prądu na P-MOSFET i tranzystorze PNP między VBUS a VIN_BULK. Gdy prąd
przez R6 przekroczy ≈ 0,65 V / R6 (≈ 300 mA przy 2,2 Ω), Q2 się otwiera i przymyka Q1, więc zwarta kość nie
pobierze pełnego prądu z USB. Zielona dioda D1 gaśnie przy zwarciu. Firmware nie wymaga zmian.

| Element | Wartość | Uwagi |
|---|---|---|
| Q1 | AO3401A (P-MOSFET, SOT-23) | dowolny P-MOSFET sterowany logiką, V<sub>DS</sub> ≥ 20 V, I<sub>D</sub> ≥ 1 A |
| Q2 | BC857 (PNP, SOT-23) | albo BC557 / 2N3906 |
| R6 | 2,2 Ω, 0,5 W | ustala limit: I ≈ 0,65 V / R6 (≈ 300 mA) – wystarcza do testu PMIC z włączonymi regulatorami; 4,7 Ω ≈ 140 mA tylko do obsługi SPD |
| R7 | 10k | utrzymuje Q1 włączony |
| D1 + R5 | LED + 1k | wskaźnik „5V OK”, opcjonalny |

To ogranicznik, a nie bezpiecznik elektroniczny: przy zwarciu Q1 wydziela ≈ 1,3 W i element w SOT-23 nagrzewa
się w kilka sekund, więc odłącz USB od razu, gdy D1 zgaśnie (albo użyj większego P-MOSFET-a, np. AO4407A w SO-8).
Alternatywy: scalony klucz z ograniczeniem prądu (np. AP2553) albo bezpiecznik PTC 0,5 A.

![Schemat z zabezpieczeniem przeciwzwarciowym](docs/wiring-protected.png)

## Wsady SPD
Gotowe wsady według modułów ze sprzedaży są w [`spd-dumps/`](spd-dumps/README.md), np. Samsung 32 GB DDR5-4800
2Rx8 (oryginalny zrzut) i Samsung 16 GB DDR5-4800 1Rx8 (przerobiony, jeszcze nie testowany na sprzęcie).

## Wgrywanie firmware
**Gotowy plik:** pobierz `SpdReaderWriterRP2040.uf2` z ostatniego buildu GitHub Actions (albo z wydania),
przytrzymaj **BOOTSEL** przy podłączaniu Pico i skopiuj plik na dysk `RPI-RP2`.

**Arduino IDE:**
1. Preferences → Additional boards manager URLs:
   `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json`
2. Boards Manager → zainstaluj „Raspberry Pi Pico/RP2040”.
3. Płytka: Raspberry Pi Pico, USB Stack: Pico SDK.
4. Otwórz `SpdReaderWriterRP2040/SpdReaderWriterRP2040.ino` i wgraj
   (za pierwszym razem przytrzymaj BOOTSEL przy podłączaniu USB).

**arduino-cli:**
```
arduino-cli core update-index --additional-urls https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
arduino-cli core install rp2040:rp2040 --additional-urls https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
arduino-cli compile --fqbn rp2040:rp2040:rpipico --output-dir build SpdReaderWriterRP2040
cp build/SpdReaderWriterRP2040.ino.uf2 /Volumes/RPI-RP2/
```
Ostatnia linia jest dla macOS; na Linuksie/Windows skopiuj plik `.uf2` na dysk `RPI-RP2` w menedżerze plików.

Po wgraniu Pico widać jako port szeregowy USB: `/dev/cu.usbmodem…` (macOS), `/dev/ttyACM0` (Linux)
albo `COMx` (Windows). Na Linuksie dodaj się do grupy `dialout` (`sudo usermod -aG dialout $USER` i zaloguj się
ponownie), żeby mieć dostęp do portu bez roota.

## Przygotowanie narzędzi
Wymaga Pythona 3.9 lub nowszego.
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
Na Windows użyj `py -m venv .venv` i `.venv\Scripts\python` zamiast `.venv/bin/python` we wszystkich poleceniach.

## Interfejs WWW
```
.venv/bin/python tools/web_ui.py            # http://127.0.0.1:8765
.venv/bin/python tools/web_ui.py --port 9000
```
Serwer nasłuchuje tylko na `127.0.0.1`. Język jest brany z przeglądarki, można go zmienić w nagłówku,
a wybór jest zapamiętywany.

## Wiersz poleceń
Zamień `/dev/cu.usbmodem1101` na swój port (patrz [Wgrywanie firmware](#wgrywanie-firmware)).
```
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 info
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 dump modul.bin
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 regs
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 pmic
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 pmic on
.venv/bin/python tools/spd_tool.py /dev/cu.usbmodem1101 write modul.bin
.venv/bin/python tools/spd_decode.py modul.bin pl
```

## Diagnostyka PMIC
Programator nie przetestuje kości DRAM (do tego potrzebny jest kontroler pamięci – użyj MemTest86 w PC),
ale sprawdzi sekcję zasilania modułu, która w DDR5 psuje się najczęściej:
- **Odczytaj** (`pmic`): czy PMIC odpowiada na I²C, VIN_BULK, LDO 1,8 V / 1,0 V, temperatura
  i trwały dziennik błędów z poprzedniego zasilania. Regulatory pozostają wyłączone.
- **Test z włączonymi regulatorami** (`pmic on`): na ok. sekundę ustawia PWR_EN w stan wysoki, mierzy
  ADC-em PMIC napięcia VDD (SWA), VDDQ (SWB) i VPP (SWC), czyta flagi power-good, przepięcia/podnapięcia
  i limitu prądu, po czym wyłącza PWR_EN. Flaga limitu prądu lub podnapięcia zwykle oznacza zwarcie
  szyny (kondensator albo kość DRAM).

PWR_EN jest sterowany z GP14 przez R3. Przy włączonych regulatorach moduł pobiera więcej prądu z USB – opcjonalny
ogranicznik z R6 = 2,2 Ω (≈ 300 mA) na to pozwala; przy mniejszym limicie (np. 4,7 Ω) zmostkuj R6 na czas testu.
Układ rejestrów według mapy PMIC JEDEC dla modułów klienckich (sprawdzony z publicznym datasheetem FP9968);
ADC czytany przez R30/R31, które można zapisywać w trybie secure.

## Edycja SPD (DDR5SPDEditor)
```
git submodule update --init
brew install qt cmake
cmake -S external/DDR5SPDEditor -B external/DDR5SPDEditor/build -DCMAKE_PREFIX_PATH="$(brew --prefix qt)"
cmake --build external/DDR5SPDEditor/build
open external/DDR5SPDEditor/build/DDR5SPDEditor.app
```
Polecenia powyżej są dla macOS (Homebrew). Na Linuksie/Windows zainstaluj Qt 6 i CMake i postępuj według
[README DDR5SPDEditor](https://github.com/edlf/DDR5SPDEditor#building).

Schemat pracy: odczyt w UI → **Zapisz .bin**, edycja w DDR5SPDEditor, potem zapis w UI.
Zapisuj tylko plik z poprawnym CRC (UI pokazuje „CRC bloku 0-509”).

## Dodanie języka
1. Dodaj kod języka do `LANGS` i teksty do `MESSAGES` w `tools/i18n.py`.
2. Dodaj ten sam kod do słownika `I18N` w `tools/web/index.html`.
3. Dodaj `README.<kod>.md` i link na górze plików README.

## Autorzy i podziękowania
Ten projekt powstał dzięki pracy innych – dziękuję!

- **[1a2m3](https://github.com/1a2m3)** – autor [SPD-Reader-Writer](https://github.com/1a2m3/SPD-Reader-Writer):
  oryginalnego firmware Arduino, protokołu szeregowego i programu SPD-RW, na których oparty jest ten port.
- **[edlf](https://github.com/edlf)** – autor [DDR5SPDEditor](https://github.com/edlf/DDR5SPDEditor),
  edytora DDR5 SPD/XMP/EXPO dołączonego jako submoduł, oraz jego współtwórcy.
  
Port na RP2040, interfejs WWW i narzędzia: **Patryk Glądys**.

## Licencja
[GPL-3.0](LICENSE)
