/*
    SPD Reader/Writer - RP2040 (Raspberry Pi Pico) port
   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
   Based on the Arduino firmware from https://github.com/1a2m3/SPD-Reader-Writer
   Original (C) 1a2m3, licensed under GPL-3.0. This port is GPL-3.0 as well.

   The serial protocol is identical to the original (FW_VER 20231207),
   so it works with the SPD-RW desktop application.

   Changes compared to the original:
   - arduino-pico core (Earle Philhower), I2C on GP4/GP5,
   - EEPROM emulated in flash (begin/commit),
   - no AVR TWI registers (DDR4 page read goes through Wire),
   - timeouts instead of endless loops when there is no ACK,
   - optional VHV/SA1 pins (-1 = not present, DDR5-only board),
   - PWR_EN control (GP14), also at runtime: PinControl with pin 2
     (Enable/Disable/Get) - an extension, unused by the desktop application.
*/

#include <Wire.h>
#include <EEPROM.h>
#include "SpdReaderWriterSettings.h"

#define FW_VER 20231207  // Firmware version number (YYYYMMDD) - must match the PC application

#ifndef _BV
#define _BV(bit) (1UL << (bit))
#endif

// RAM RSWP support bitmasks
#define DDR5 _BV(5)  // Offline mode
#define DDR4 _BV(4)  // VHV control
#define DDR3 _BV(3)  // VHV+SA1 controls

// SPD5 hub registers
#define MR0  0x00  // Device Type; Most Significant Byte
#define MR1  0x01  // Device Type; Least Significant Byte
#define MR6  0x06  // Device Write Recovery Time Capability
#define MR11 0x0B  // I2C Legacy Mode Device Configuration
#define MR12 0x0C  // Write Protection For NVM Blocks [7:0]
#define MR13 0x0D  // Write Protection for NVM Blocks [15:8]
#define MR14 0x0E  // Device Configuration - Host and Local Interface IO
#define MR18 0x12  // Device Configuration
#define MR20 0x14  // Clear Register MR52 Error Status Command
#define MR48 0x30  // Device Status
#define MR52 0x34  // Hub, Thermal and NVM Error Status

#define PMIC (0b1001 << 3)  // PMIC local device type ID

// SPD5 hub device type data
#define SPD5_NO 0x5108  // SPD5 Hub Device
#define SPD5_TS 0x5118  // SPD5 Hub Device w/ Temp Sensor

// DDR4 EEPROM page commands
#define SPA0 0x6C  // Set Page Address 0
#define SPA1 0x6E  // Set Page Address 1
#define RPA  0x6D  // Read Page Address

// EEPROM RSWP commands
#define RPS0 0x63
#define RPS1 0x69
#define RPS2 0x6B
#define RPS3 0x61

#define SWP0 0x62
#define SWP1 0x68
#define SWP2 0x6A
#define SWP3 0x60

#define CWP  0x66

// EEPROM PSWP commands
#define PWPB 0b0110

// EEPROM data
#define DNC 0x00  // "Do not care" byte

// Device responses
#define RESPONSE '&'
#define ALERT    '@'
#define UNKNOWN  '?'

// Templates
#define A1_MASK 0b11001100

// Device alerts
#define SLAVEINC '+'
#define SLAVEDEC '-'
#define CLOCKINC '/'
#define CLOCKDEC '\\'

// Device name settings
#define NAMELENGTH 16

// Device settings
#define EEPROM_SIZE    256   // Emulated EEPROM size (flash)
#define DEVICESETTINGS 0x20  // EEPROM location to store device settings
#define CLOCKMODE      0     // Bit position for I2C clock settings
#define FASTMODE       true
#define STDMODE        false

// I2C clock frequencies (nazwa zmieniona z "clock" - koliduje z clock() z time.h)
const uint32_t i2cClocks[] = { 100000, 400000 };

// Timeouts
#define I2C_TIMEOUT_MS   10
#define WIP_TIMEOUT_MS   50   // max wait for an NVM write to finish (MR48[3])

// Global variables
uint8_t eepromPageAddress;     // Initial EEPROM page address
uint8_t slaveCountCurrent;     // Current number of slave addresses on I2C bus
uint8_t slaveCountLast;        // Last number of slave addresses on I2C bus
bool i2cClockCurrent;          // Current I2C clock mode
bool i2cClockLast;             // Last I2C clock mode
bool cmdExecuting;             // Indicates an input command is being executed
uint8_t responseBuffer[32];    // Response body buffer
uint8_t responseLength;        // Output response body length and index
bool eepromDirty;              // Emulated EEPROM needs commit

// Device commands
enum Command : uint8_t {
  Get     = ((uint8_t)-1),
  Disable = 0,
  Enable,

  ReadByte,
  WriteByte,
  WritePage,
  WriteTest,
  Ddr4Detect,
  Ddr5Detect,
  Spd5HubReg,
  Size,
  ScanBus,
  BusClock,
  ProbeAddress,
  PinControl,
  PinReset,
  Rswp,
  Pswp,
  RswpReport,
  Version,
  Test,
  Name,
  FactoryReset,
};

// Config pin enum
enum pin {
  HV_FEEDBACK = -1,
  HV_SWITCH,
  SA1_SWITCH,
  PWR_EN_SWITCH,  // RP2040 port extension: PMIC enable (PWR_EN, pin 151)
};

typedef struct {
  pin number;
  const int name;
  bool defaultState;
  uint8_t mode;
} pinData;

pinData ConfigPin[] = {
  { HV_SWITCH,   HV_EN,  false, OUTPUT },
  { SA1_SWITCH,  SA1_EN, true,  OUTPUT },
  { HV_FEEDBACK, HV_FB,  false, INPUT  },
};

const size_t pinCount = sizeof(ConfigPin) / sizeof(ConfigPin[0]);

// Function prototypes (needed for default/overloaded args)
uint8_t getPageAddress(bool lowLevel = false);
uint8_t readReg(uint8_t address, uint8_t memReg, bool resetPage);
uint8_t readReg(uint8_t address, uint8_t memReg);
uint8_t scanBus(uint8_t startAddress, uint8_t endAddress);
uint8_t scanBus();
bool ddr4Detect();
bool ddr4Detect(uint8_t address);
bool ddr5Detect(uint8_t address);
bool resetPins();
bool setHighVoltage(bool state);
bool getHighVoltage();
bool setConfigPin(int pin, bool state);
bool getConfigPin(int pin);
bool getI2cClockMode();
uint8_t getQuantity();
void setDdr4PageAddress(uint8_t pageNumber);
bool probeDeviceTypeId(uint8_t deviceSelectCode);
bool probeBusAddress(uint8_t address);
bool validateEepromAddress(uint8_t address);
bool validatePmicAddress(uint8_t address);
bool writeReg(uint8_t address, uint8_t memReg, uint8_t value);
void adjustPageAddress(uint8_t address, uint16_t offset);
bool ddr5GetOfflineMode();
String getName();


/*  -=  Optional pin helpers  =-  */

inline void pinWrite(int p, bool state) {
  if (p >= 0) digitalWrite(p, state);
}

inline bool pinRead(int p) {
  return (p >= 0) && digitalRead(p) == HIGH;
}

inline bool hvAvailable() {
  return HV_EN >= 0 && HV_FB >= 0;
}


/*  -=  Emulated EEPROM helpers  =-  */

void eepromUpdate(int addr, uint8_t value) {
  if (EEPROM.read(addr) != value) {
    EEPROM.write(addr, value);
    eepromDirty = true;
  }
}

void eepromCommit() {
  if (eepromDirty) {
    EEPROM.commit();
    eepromDirty = false;
  }
}


void setup() {

  // PWR_EN - set as early as possible
  if (PWR_EN_PIN >= 0) {
    pinMode(PWR_EN_PIN, OUTPUT);
    digitalWrite(PWR_EN_PIN, PWR_EN_STATE);
  }

  // Set up config pins
  for (uint8_t i = 0; i < pinCount; i++) {
    if (ConfigPin[i].name >= 0) {
      pinMode(ConfigPin[i].name, ConfigPin[i].mode);
    }
  }

  // Emulated EEPROM (flash)
  EEPROM.begin(EEPROM_SIZE);

  // Initiate and join the I2C bus as a master on GP4/GP5
  Wire.setSDA(I2C_SDA);
  Wire.setSCL(I2C_SCL);
  Wire.begin();
  Wire.setTimeout(I2C_TIMEOUT_MS);

  // Reset config pins
  resetPins();

  // Setup I2C clock
  Wire.setClock(i2cClocks[getI2cClockMode()]);
  i2cClockCurrent = getI2cClockMode();
  i2cClockLast = i2cClockCurrent;

  // Give SPD hub time to power up
  delay(20);

  // Scan I2C bus
  slaveCountCurrent = getQuantity();
  slaveCountLast = slaveCountCurrent;

  // Reset DDR4 EEPROM page address
  setDdr4PageAddress(0);

  // Start serial data transmission
  PORT.begin(BAUD_RATE);
  PORT.setTimeout(100);  // Input timeout in ms

  // Wait for serial port connection (host must assert DTR)
  while (!PORT) {
    delay(1);
  }

  // Send a true response when the device is ready
  Respond(true);
  OutputResponse();
}

void loop() {

  resetPinsInternal();

  if (PORT.available()) {
    parseCommand();
  }

  i2cMonitor();
}

// Process input commands and data
void parseCommand() {

  if (!PORT.available()) {
    cmdExecuting = false;
    return;
  }

  cmdExecuting = true;

  switch ((uint8_t)PORT.read()) {
    case Command::ReadByte:     cmdRead();             break;
    case Command::WriteByte:    cmdWriteByte();        break;
    case Command::WritePage:    cmdWritePage();        break;
    case Command::ScanBus:      cmdScanBus();          break;
    case Command::ProbeAddress: cmdProbeBusAddress();  break;
    case Command::BusClock:     cmdBusClock();         break;
    case Command::PinControl:   cmdPinControl();       break;
    case Command::PinReset:     cmdPinReset();         break;
    case Command::Rswp:         cmdRSWP();             break;
    case Command::Pswp:         cmdPSWP();             break;
    case Command::WriteTest:    cmdWriteTest();        break;
    case Command::Version:      cmdVersion();          break;
    case Command::Test:         cmdTest();             break;
    case Command::RswpReport:   cmdRswpRespond();      break;
    case Command::Ddr4Detect:   cmdDdr4Detect();       break;
    case Command::Ddr5Detect:   cmdDdr5Detect();       break;
    case Command::Spd5HubReg:   cmdSpd5Hub();          break;
    case Command::Size:         cmdSize();             break;
    case Command::Name:         cmdName();             break;
    case Command::FactoryReset: cmdFactoryReset();     break;
  }

  OutputResponse();

  cmdExecuting = false;
}


/*  -=  Response handlers  =-  */

void Respond(uint8_t inputData) {
  if (responseLength < sizeof(responseBuffer)) {
    responseBuffer[responseLength] = inputData;
    responseLength++;
  }
}

void Respond(uint8_t* inputData, size_t length) {
  for (size_t i = 0; i < length; i++) {
    Respond(inputData[i]);
  }
}

void Respond(String inputData) {
  for (size_t i = 0; i < inputData.length(); i++) {
    Respond((uint8_t)inputData[i]);
  }
}

void OutputResponse() {
  if (responseLength > 0) {

    uint8_t checkSum = 0;
    for (uint8_t i = 0; i < responseLength; i++) {
      checkSum += responseBuffer[i];
    }

    PORT.write(RESPONSE);
    PORT.write(responseLength);
    PORT.write(responseBuffer, responseLength);
    PORT.write(checkSum);

    PORT.flush();

    responseLength = 0;
    memset(responseBuffer, 0x00, sizeof(responseBuffer));
  }
}


/*  -=  Command handlers  =-  */

void cmdRead() {
  uint8_t buffer[4] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint16_t offset = buffer[1] << 8 | buffer[2];
  uint8_t length  = buffer[3];

  // Response body is limited to 32 bytes
  if (length > sizeof(responseBuffer)) {
    length = sizeof(responseBuffer);
  }
  if (length == 0) {
    Respond(false);
    return;
  }

  uint8_t data[sizeof(responseBuffer)] = { 0 };
  readByte(address, offset, length, data);

  Respond(data, length);
}

void cmdWriteByte() {
  uint8_t buffer[4] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint16_t offset = buffer[1] << 8 | buffer[2];
  uint8_t data    = buffer[3];

  Respond(writeByte(address, offset, data));
}

void cmdWritePage() {
  uint8_t buffer[4] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint16_t offset = buffer[1] << 8 | buffer[2];
  uint8_t length  = buffer[3];

  if (length == 0) {
    Respond(0);
    return;
  }

  // Always consume the payload so the input stream stays in sync
  uint8_t data[256];
  PORT.readBytes(data, length);

  if (length > 16) {
    Respond(false);
    return;
  }

  Respond(writePage(address, offset, length, data));
}

void cmdScanBus() {
  Respond(scanBus());
}

void cmdTest() {
  Respond(true);
}

void cmdRswpRespond() {
  Respond(rswpSupportTest());
}

void cmdDdr4Detect() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));
  Respond(ddr4Detect(buffer[0]));
}

void cmdDdr5Detect() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));
  Respond(ddr5Detect(buffer[0]));
}

void cmdSpd5Hub() {
  uint8_t buffer[3] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint8_t memReg  = buffer[1];
  uint8_t command = buffer[2];

  // Write payload must be consumed even if the hub is missing
  uint8_t data[1] = { 0 };
  if (command == Command::Enable) {
    PORT.readBytes(data, sizeof(data));
  }

  if (!ddr5Detect(address)) {
    Respond(false);
    return;
  }

  if (command == Command::Enable) {
    Respond(writeReg(address, memReg, data[0]));
  }
  else if (command == Command::Get) {
    Respond(readReg(address, memReg));
  }
  else {
    Respond(false);
  }
}

void cmdSize() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint16_t size = 0;

  if (probeBusAddress(address)) {
    if (validateEepromAddress(address)) {
      if (ddr5Detect(address)) {
        size = 1024;
      }
      else {
        if (getQuantity() == 1) {
          size = ddr4Detect() ? 512 : 256;
        }
        else if (getQuantity() > 1) {
          if (!ddr4Detect()) {
            size = 256;
          }
        }
      }
    }
    else if (validatePmicAddress(address)) {
      size = 256;
    }
  }

  if (!size) {
    uint8_t keyByte[1] = { 0 };
    readByte(address, 0x02, 1, keyByte);
    if (0x0C <= keyByte[0] && keyByte[0] <= 0x11) {
      size = 512;
    }
  }

  // Bit position matching SpdReaderWriterDll.Spd.DataLength.Length array index
  for (uint8_t i = 0; i <= 3; i++) {
    if (bitRead(highByte(size), i)) {
      Respond(i + 1);
      return;
    }
  }

  Respond(0);
}

void cmdVersion() {
  uint32_t ver = FW_VER;
  uint8_t data[4];
  for (uint8_t i = 0; i < 4; i++) {
    data[i] = (ver >> (8 * i)) & 0xFF;  // little endian, as in the original
  }
  Respond(data, sizeof(data));
}

void cmdName() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  if (buffer[0] == Command::Get) {
    Respond(getName());
  }
  else if (buffer[0] > 0 && buffer[0] <= NAMELENGTH) {
    char name[NAMELENGTH + 1] = { 0 };
    PORT.readBytes(name, buffer[0]);
    name[buffer[0]] = 0;
    Respond(setName(name));
  }
  else {
    Respond(false);
  }
}

void cmdProbeBusAddress() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));
  Respond(probeBusAddress(buffer[0]));
}

void cmdBusClock() {
  uint8_t buffer[1] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  if (buffer[0] == FASTMODE || buffer[0] == STDMODE) {
    setI2cClockMode(buffer[0]);
    Respond(getI2cClockMode() == (bool)buffer[0]);
  }
  else if (buffer[0] == Command::Get) {
    Respond(getI2cClockMode());
  }
  else {
    Respond(false);
  }
}

void cmdFactoryReset() {
  Respond(factoryReset());
}

void cmdRSWP() {
  uint8_t buffer[3] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint8_t block   = buffer[1];
  uint8_t state   = buffer[2];

  if (state == Command::Enable) {
    Respond(setRswp(address, block));
  }
  else if (state == Command::Disable) {
    Respond(clearRswp(address));
  }
  else if (state == Command::Get) {
    Respond(getRswp(address, block));
  }
  else {
    Respond(false);
  }
}

void cmdPSWP() {
  uint8_t buffer[2] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint8_t state   = buffer[1];

  if (state == Command::Enable) {
    Respond(setPswp(address));
  }
  else if (state == Command::Get) {
    Respond(getPswp(address));
  }
  else {
    Respond(false);
  }
}

void cmdWriteTest() {
  uint8_t buffer[3] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t address = buffer[0];
  uint16_t offset = buffer[1] << 8 | buffer[2];

  uint8_t data[1] = { 0 };
  Respond(readByte(address, offset, 1, data) && writeByte(address, offset, data[0]));
}

void cmdPinControl() {
  uint8_t buffer[2] = { 0 };
  PORT.readBytes(buffer, sizeof(buffer));

  uint8_t pinNum = buffer[0];
  uint8_t state  = buffer[1];

  if (pinNum == SA1_SWITCH) {
    if (state == Command::Enable || state == Command::Disable) {
      Respond(setConfigPin(SA1_EN, state));
    }
    else if (state == Command::Get) {
      Respond(getConfigPin(SA1_EN));
    }
    else {
      Respond(false);
    }
  }
  else if (pinNum == HV_SWITCH) {
    if (state == Command::Enable || state == Command::Disable) {
      Respond(setHighVoltage(state));
    }
    else if (state == Command::Get) {
      Respond(getHighVoltage());
    }
    else {
      Respond(0);
    }
  }
  else if (pinNum == PWR_EN_SWITCH) {
    if (PWR_EN_PIN < 0) {
      Respond(false);  // PWR_EN is not wired to a GPIO
    }
    else if (state == Command::Enable || state == Command::Disable) {
      digitalWrite(PWR_EN_PIN, state);
      Respond(digitalRead(PWR_EN_PIN) == state);
    }
    else if (state == Command::Get) {
      Respond(digitalRead(PWR_EN_PIN) == HIGH);
    }
    else {
      Respond(false);
    }
  }
  else {
    Respond(false);
  }
}

void cmdPinReset() {
  Respond(resetPins());
}


/*  -=  Read/Write functions  =-  */

// Reads bytes from EEPROM into data buffer
bool readByte(uint8_t address, uint16_t offset, uint8_t length, uint8_t* data) {

  uint8_t _offset = lowByte(offset);

  if (ddr5Detect(address)) {
    _offset |= 0x80;
  }

  adjustPageAddress(address, offset);

  Wire.beginTransmission(address);
  Wire.write(_offset);

  if (Wire.endTransmission(false) != 0) {
    return false;
  }

  uint8_t received = Wire.requestFrom(address, length);

  for (uint8_t i = 0; i < length; i++) {
    data[i] = (i < received && Wire.available()) ? Wire.read() : 0xFF;
  }

  return received == length;
}

// Writes a single byte to EEPROM
bool writeByte(uint8_t address, uint16_t offset, uint8_t data) {
  uint8_t input[1] = { data };
  return writePage(address, offset, 1, input);
}

// Writes a page (multiple bytes) to EEPROM
bool writePage(uint8_t address, uint16_t offset, uint8_t length, uint8_t* data) {

  // Avoid page or block boundary overlapping
  if ((offset % 16 + length) > 16) {
    return false;
  }

  bool isDdr5 = ddr5Detect(address);

  // Check if the block is write protected
  if (isDdr5 && ddr5GetOfflineMode()) {
    uint8_t block = offset / 64;
    if (getRswp(address, block)) {
      return false;
    }
  }

  uint16_t _offset = offset;

  if (isDdr5) {
    _offset |= 0x80;

    // Wait for previous write completion (MR48[3] = write in progress)
    uint32_t start = millis();
    while (bitRead(readReg(address, MR48), 3)) {
      if (millis() - start > WIP_TIMEOUT_MS) {
        return false;
      }
    }
  }

  adjustPageAddress(address, offset);

  Wire.beginTransmission(address);
  Wire.write((uint8_t)(_offset));
  Wire.write(data, length);
  uint8_t status = Wire.endTransmission();

  delay(10);

  return status == 0;
}

// Reads data from SPD5 hub register (/w reset page fix)
uint8_t readReg(uint8_t address, uint8_t memReg) {
  return readReg(address, memReg, true);
}

// Reads data from SPD5 hub register
uint8_t readReg(uint8_t address, uint8_t memReg, bool resetPage) {

  if (memReg >= 128) {
    return false;
  }

  if (resetPage) {
    adjustPageAddress(address, 0);
  }

  Wire.beginTransmission(address);
  Wire.write(memReg & 0x7F);
  if (Wire.endTransmission(false) != 0) {
    return false;
  }

  if (Wire.requestFrom(address, (uint8_t)1) < 1 || !Wire.available()) {
    return false;
  }

  return Wire.read();
}

// Writes data to SPD5 hub register (only MR11..MR13 allowed)
bool writeReg(uint8_t address, uint8_t memReg, uint8_t value) {

  if (memReg >= 128 || !(MR11 <= memReg && memReg <= MR13)) {
    return false;
  }

  Wire.beginTransmission(address);
  Wire.write(memReg);
  Wire.write(value);

  // Writing to MR12/MR13 must be followed by Stop to let the hub update
  uint8_t status = Wire.endTransmission();

  delay(memReg == MR11 ? 0 : 10);

  return status == 0;
}


/*  -=  RSWP functions  =-  */

bool setRswp(uint8_t address, uint8_t block) {

  if (block > 15) {
    return false;
  }

  // DDR5 RSWP
  if (ddr5Detect(address)) {
    uint8_t memReg = MR12 + bitRead(block, 3);
    uint8_t currentValue = readReg(address, memReg);
    uint8_t updatedValue = 1 << (block & 0b111);
    return writeReg(address, memReg, currentValue | updatedValue);
  }

  // DDR4 & older RSWP - wymaga VHV
  uint8_t commands[] = { SWP0, SWP1, SWP2, SWP3 };
  uint8_t cmd = commands[(0 < block && block <= 3) ? block : 0];

  bool result = false;

  if (setHighVoltage(true)) {
    if (block == 0) {
      setConfigPin(SA1_EN, false);
    }
    if (block > 0 && !ddr4Detect()) {
      result = false;
    }
    else {
      result = probeDeviceTypeId(cmd);
    }
    resetPins();
  }

  return result;
}

bool getRswp(uint8_t address, uint8_t block) {

  if (ddr5Detect(address)) {
    return (block <= 15)
      ? readReg(address, MR12 + bitRead(block, 3)) & (1 << (block & 0b111))
      : false;
  }

  uint8_t commands[] = { RPS0, RPS1, RPS2, RPS3 };
  uint8_t cmd = (0 < block && block <= 3) ? commands[block] : commands[0];

  if (block == 0 && !ddr4Detect()) {
    setHighVoltage(true);
  }

  bool status = probeDeviceTypeId(cmd);

  resetPins();

  return !status;
}

bool clearRswp(uint8_t address) {

  if (ddr5Detect(address)) {
    return ddr5GetOfflineMode()
      ? writeReg(address, MR12, 0) && readReg(address, MR12) == 0 &&
        writeReg(address, MR13, 0) && readReg(address, MR13) == 0
      : false;
  }

  if (!ddr4Detect(address)) {
    setConfigPin(SA1_EN, true);
  }

  if (setHighVoltage(true)) {
    bool result = probeDeviceTypeId(CWP);
    resetPins();
    return result;
  }

  return false;
}

uint8_t rswpSupportTest() {

  resetPins();

  if (!scanBus()) {
    return 0;
  }

  uint8_t rswpSupport = 0;

  if (ddr5GetOfflineMode()) {
    rswpSupport |= DDR5;
  }

  if (setHighVoltage(true)) {
    rswpSupport |= DDR4;
    if (setConfigPin(SA1_EN, true) && setConfigPin(SA1_EN, false)) {
      rswpSupport |= DDR3;
    }
  }

  resetPins();

  return rswpSupport;
}


/*  -=  High Voltage (9V) functions  =-  */

bool setHighVoltage(bool state) {

  // No VHV circuit: disabling always "succeeds", enabling always fails
  if (!hvAvailable()) {
    return !state;
  }

  digitalWrite(HV_EN, state);

  uint32_t start = millis();
  while (millis() - start < 25) {
    if (getHighVoltage() == state) {
      return true;
    }
  }

  return false;
}

bool getHighVoltage() {
  return hvAvailable() && digitalRead(HV_FB) == HIGH;
}


/*  -=  PSWP functions  =-  */

bool setPswp(uint8_t address) {

  if (ddr4Detect(address) || ddr5Detect(address)) {
    return false;
  }

  uint8_t cmd = (address & 0b111) | (PWPB << 3);

  Wire.beginTransmission(cmd);
  Wire.write(DNC);
  Wire.write(DNC);
  return Wire.endTransmission() == 0;
}

bool getPswp(uint8_t address) {

  uint8_t cmd = (address & 0b111) | (PWPB << 3);

  Wire.beginTransmission(cmd);
  Wire.write(DNC);
  return Wire.endTransmission() == 0;  // true if PSWP is not set
}


/*  -=  EEPROM Page functions (DDR4)  =-  */

uint8_t getPageAddress(bool lowLevel) {

  if (!lowLevel) {
    return eepromPageAddress;
  }

  // RPA (0x6D) = 7-bit 0x36 + read bit. ACK = page 0, NACK = page 1.
  // Replaces the direct AVR TWI register access of the original.
  return (Wire.requestFrom((uint8_t)(RPA >> 1), (uint8_t)1) > 0) ? 0 : 1;
}

void setDdr4PageAddress(uint8_t pageNumber) {
  probeDeviceTypeId((pageNumber == 0) ? SPA0 : SPA1);
  eepromPageAddress = pageNumber;
}

void adjustPageAddress(uint8_t address, uint16_t offset) {

  if (!validateEepromAddress(address) || offset >= 1024) {
    return;
  }

  uint8_t page;

  // DDR5: page number in MR11[2:0], 128 bytes per page
  if (ddr5Detect(address)) {
    page = offset >> 7;
    writeReg(address, MR11, page);
    return;
  }

  // Assume DDR4
  if (offset < 512) {
    page = bitRead(offset, 8);
    if (getPageAddress() != page) {
      setDdr4PageAddress(page);
      eepromPageAddress = page;
    }
  }
}


/*  -=  Device settings functions =-  */

bool setName(String name) {
  for (uint8_t i = 0; i < name.length(); i++) {
    eepromUpdate(i, name[i]);
  }
  eepromUpdate(name.length(), 0);
  eepromCommit();

  return name == getName();
}

String getName() {
  char deviceNameChar[NAMELENGTH + 1];
  for (uint8_t i = 0; i < NAMELENGTH; i++) {
    deviceNameChar[i] = EEPROM.read(i);
  }
  deviceNameChar[NAMELENGTH] = 0;
  return String(deviceNameChar);
}

bool getSettings(uint8_t name) {
  return bitRead(EEPROM.read(DEVICESETTINGS), name);
}

bool saveSettings(uint8_t name, uint8_t value) {
  uint8_t currentSettings = EEPROM.read(DEVICESETTINGS);
  bitWrite(currentSettings, name, value);
  eepromUpdate(DEVICESETTINGS, currentSettings);
  eepromCommit();

  return getSettings(name) == (bool)value;
}


/*  -=  I2C bus functions  =-  */

bool setI2cClockMode(bool mode) {
  saveSettings(CLOCKMODE, mode ? FASTMODE : STDMODE);
  Wire.setClock(i2cClocks[mode]);
  return getI2cClockMode() == mode;
}

bool getI2cClockMode() {
  return getSettings(CLOCKMODE);
}

// Scans I2C bus range 80-87 (0x50-0x57)
uint8_t scanBus() {
  return scanBus(80, 87);
}

uint8_t scanBus(uint8_t startAddress, uint8_t endAddress) {

  uint8_t totalAddresses = endAddress - startAddress;

  if (totalAddresses > 7) {
    return 0;
  }

  uint8_t response = 0;

  for (uint8_t i = 0; i <= totalAddresses; i++) {
    if (probeBusAddress(i + startAddress)) {
      response |= 1 << i;
    }
  }

  return response;
}

uint8_t getQuantity() {
  return bitCount(scanBus());
}

uint8_t bitCount(uint8_t bitMask) {
  uint8_t quantity = 0;
  for (uint8_t i = 0; i <= 7; i++) {
    if (bitRead(bitMask, i)) {
      quantity++;
    }
  }
  return quantity;
}

void i2cMonitor() {

  if (cmdExecuting) {
    return;
  }

  bool i2cPause = false;

  // Slave address monitor (only when VHV is off)
  if (!pinRead(HV_EN) && !pinRead(HV_FB)) {
    slaveCountCurrent = getQuantity();

    if (slaveCountCurrent != slaveCountLast) {
      uint8_t buffer[] = { ALERT, (uint8_t)(slaveCountCurrent < slaveCountLast ? SLAVEDEC : SLAVEINC) };
      PORT.write(buffer, sizeof(buffer));
      slaveCountLast = slaveCountCurrent;
      i2cPause = true;
    }
  }

  // I2C clock monitor
  i2cClockCurrent = getI2cClockMode();

  if (i2cClockCurrent != i2cClockLast) {
    uint8_t buffer[] = { ALERT, (uint8_t)(i2cClockCurrent < i2cClockLast ? CLOCKDEC : CLOCKINC) };
    PORT.write(buffer, sizeof(buffer));
    i2cClockLast = i2cClockCurrent;
  }

  if (i2cPause) {
    delay(10);
  }

  PORT.flush();
}

bool setConfigPin(int pin, bool state) {

  if (pin < 0) {
    return false;  // pin not present on this board
  }

  digitalWrite(pin, state);

  if (pin == SA1_EN) {
    uint32_t start = millis();
    while (millis() - start < 10) {
      if (scanBus() & (state ? A1_MASK : ~A1_MASK)) {
        return true;
      }
    }
    return false;
  }

  return getConfigPin(pin) == state;
}

bool getConfigPin(int pin) {
  if (pin < 0) {
    return false;
  }
  return pin == SA1_EN ? (scanBus() & A1_MASK) : digitalRead(pin);
}

// Reset config pins w/ feedback (absent pins count as OK)
bool resetPins() {
  bool ok = true;

  // PWR_EN back to its safe default (PMIC regulators off by default)
  pinWrite(PWR_EN_PIN, PWR_EN_STATE);

  if (hvAvailable()) {
    ok = ok && setHighVoltage(ConfigPin[HV_SWITCH].defaultState);
  }
  else {
    pinWrite(HV_EN, ConfigPin[HV_SWITCH].defaultState);
  }

  if (SA1_EN >= 0) {
    ok = ok && setConfigPin(SA1_EN, ConfigPin[SA1_SWITCH].defaultState);
  }

  return ok;
}

// Reset config pins w/o feedback
void resetPinsInternal() {
  for (uint8_t i = 0; i < pinCount; i++) {
    if (ConfigPin[i].mode == OUTPUT) {
      pinWrite(ConfigPin[i].name, ConfigPin[i].defaultState);
    }
  }
}

// DDR5 offline mode (HSA tied to GND) - MR48[2]
bool ddr5GetOfflineMode() {
  return ddr5Detect(80) && bitRead(readReg(80, MR48), 2);
}

// Tests if device address ACKs (zero-length write probe)
bool probeBusAddress(uint8_t address) {
  Wire.beginTransmission(address);
  return Wire.endTransmission() == 0;
}

// Tests if device select code returns ACK (true), or NACK (false)
bool probeDeviceTypeId(uint8_t deviceSelectCode) {

  bool writeBit = !bitRead(deviceSelectCode, 0);
  uint8_t cmd = deviceSelectCode >> 1;

  if (writeBit) {
    Wire.beginTransmission(cmd);
    Wire.write(DNC);
    Wire.write(DNC);
    return Wire.endTransmission() == 0;
  }

  return Wire.requestFrom(cmd, (uint8_t)1) > 0;
}

bool ddr4Detect(uint8_t address) {
  if (!address) {
    return ddr4Detect();
  }
  return probeBusAddress(address) && ddr4Detect() && !ddr5Detect(address);
}

bool ddr4Detect() {
  setDdr4PageAddress(0);
  return getQuantity() > 0 && getPageAddress(true) == 0;
}

bool ddr5Detect(uint8_t address) {

  if (!validateEepromAddress(address) || !probeBusAddress(address)) {
    return false;
  }

#if DDR5_REQUIRE_PMIC
  if (!probeBusAddress((address & 0b111) | PMIC)) {
    return false;
  }
#endif

  // Reset page to 0 (SPD5118-Y1B000NCG fix)
  writeReg(address, MR11, 0);

  if (readReg(address, MR0, false) == highByte(SPD5_TS)) {
    uint8_t mr1 = readReg(address, MR1, false);
    return mr1 == lowByte(SPD5_TS) || mr1 == lowByte(SPD5_NO);
  }

  return false;
}

bool validateEepromAddress(uint8_t address) {
  return address >> 3 == 0b1010;
}

bool validatePmicAddress(uint8_t address) {
  return address >> 3 == PMIC >> 3;
}

bool factoryReset() {
  for (uint8_t i = 0; i <= 32; i++) {
    eepromUpdate(i, 0);
  }
  eepromCommit();
  for (uint8_t i = 0; i <= 32; i++) {
    if (EEPROM.read(i) != 0) {
      return false;
    }
  }
  return true;
}
