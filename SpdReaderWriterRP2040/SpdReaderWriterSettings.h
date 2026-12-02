/*
    SPD Reader/Writer - RP2040 (Raspberry Pi Pico) port
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
   Based on: https://github.com/1a2m3/SPD-Reader-Writer (GPL-3.0)

   Hardware settings - adjust them to your board.
*/

/* -= Communication =- */
#define PORT        Serial  // USB CDC on the RP2040
#define BAUD_RATE   115200  // Must match the PC application

/* -= I2C (HSDA / HSCL of the DDR5 slot) =- */
#define I2C_SDA     4       // GP4 -> pin 5   (HSDA)
#define I2C_SCL     5       // GP5 -> pin 4   (HSCL)

/* -= PWR_EN (pin 151) =- */
// GP14 through 1k to PWR_EN, 100k to GND.
// Set to -1 if PWR_EN is permanently tied to GND through 100k (no GP14).
#define PWR_EN_PIN      14
// LOW  = PMIC regulators off (enough for SPD access, safer)
// HIGH = PMIC regulators on (as in the original schematic: PWR_EN -> 3.3 V)
#define PWR_EN_STATE    LOW

/* -= DDR5 detection =- */
// 1 = as in the original: DDR5 is detected only if the PMIC (0x48..0x4F) answers too
// 0 = a SPD5 hub with a valid ID in MR0/MR1 is enough
#define DDR5_REQUIRE_PMIC 0

/* -= DDR3/DDR4 pins (VHV, SA1) =- */
// This board supports DDR5 only, so the pins are disabled (-1).
#define HV_EN       -1      // Enables 9V on SA0
#define HV_FB       -1      // Reads back the 9V presence
#define SA1_EN      -1      // SA1 control
