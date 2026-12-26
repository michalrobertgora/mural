#ifndef Board_h
#define Board_h

// Board-specific pins and capabilities. Exactly one MURAL_BOARD_* macro is set per
// PlatformIO env via build_flags (see platformio.ini).

// Microstepping used by both boards. On FluidNC it's written to the TMC2209s over UART;
// on the MKS DLC32 it must match the driver DIP switches (TMC2209 standalone: all OFF = 1/8).
constexpr int MICROSTEPS = 8;

#if defined(MURAL_BOARD_FLUIDNC)

#define MURAL_HAS_TMC_UART 1

constexpr int LEFT_STEP_PIN = 14;
constexpr int LEFT_DIR_PIN = 12;
constexpr int LEFT_UART_ADDR = 0;
constexpr int LEFT_DIAG_PIN = 36;

constexpr int RIGHT_STEP_PIN = 25;
constexpr int RIGHT_DIR_PIN = 26;
constexpr int RIGHT_UART_ADDR = 1;
constexpr int RIGHT_DIAG_PIN = 39;

constexpr int MOTOR_ENABLE_PIN = 13;   // Shared, active LOW

constexpr bool LEFT_DIR_INVERTED = true;
constexpr bool RIGHT_DIR_INVERTED = false;

constexpr int TMC_UART_RX_PIN = 16;
constexpr int TMC_UART_TX_PIN = 17;
constexpr float TMC_R_SENSE = 0.11;
constexpr int TMC_RMS_CURRENT_MA = 707;

#ifndef PEN_SERVO_PIN
#define PEN_SERVO_PIN 21
#endif

constexpr int I2C_SDA_PIN = 15;
constexpr int I2C_SCL_PIN = 4;

constexpr int SD_SCK_PIN = 18;
constexpr int SD_MISO_PIN = 19;
constexpr int SD_MOSI_PIN = 23;
constexpr int SD_CS_PIN = 5;

#elif defined(MURAL_BOARD_MKS_DLC32)

#define MURAL_HAS_TMC_UART 0

// STEP/DIR/EN for all drivers go through a single 74HC595 (U3). OE is tied low and MR high,
// so its outputs are random until the first latch; see ShiftRegister::begin().
constexpr int SR_DATA_PIN = 21;    // SER   (I2S_DATA on the schematic)
constexpr int SR_CLOCK_PIN = 16;   // SRCLK (I2S_BCK)
constexpr int SR_LATCH_PIN = 17;   // RCLK  (I2S_WS)

// 74HC595 output bits (Qn).
constexpr int SR_MOTOR_ENABLE_BIT = 0;   // Shared XYZ_EN, active LOW at the drivers
constexpr int SR_LEFT_STEP_BIT = 1;      // X
constexpr int SR_LEFT_DIR_BIT = 2;
constexpr int SR_RIGHT_STEP_BIT = 3;     // Z
constexpr int SR_RIGHT_DIR_BIT = 4;
// Q5/Q6 = Y step/dir (unused), Q7 = beeper (held low).

// Same as FluidNC; not yet verified on hardware. Flip one if that motor runs backwards.
constexpr bool LEFT_DIR_INVERTED = false;
constexpr bool RIGHT_DIR_INVERTED = true;

// Laser TTL output (J18 pin 3): level-shifted to 5V and pulled low at boot.
// Override with -DPEN_SERVO_PIN=22 to use the probe header (J12) instead.
#ifndef PEN_SERVO_PIN
#define PEN_SERVO_PIN 32
#endif

// I2C header J2 (1=3V3, 2=GND, 3=SDA, 4=SCL).
constexpr int I2C_SDA_PIN = 0;
constexpr int I2C_SCL_PIN = 4;

constexpr int SD_SCK_PIN = 14;
constexpr int SD_MISO_PIN = 12;
constexpr int SD_MOSI_PIN = 13;
constexpr int SD_CS_PIN = 15;

#elif defined(MURAL_BOARD_MKS_DLC32MAX)

// Makerbase MKS DLC32 MAX (ESP32-S3, 8 MB flash, CH340 USB-serial on UART0 GPIO43/44).
// Socketed standalone TMC2209 drivers on direct GPIO STEP/DIR (no shift register): microsteps
// come from the socket DIP switches (MS1 = MS2 = low for 1/8), current from the Vref pot.
// Setup and wiring: docs/dlc32-max.md.
//
// Pin sources (written for board V1.0; verify on V1.2 with the mks_dlc32max_bringup firmware):
//  - Makerbase "MKS DLC32 MAX V1.0_002 PIN.pdf"
//    https://github.com/makerbase-mks/MKS-DLC32/tree/main/MKS--DLC32-MAX-main/firmware
//  - grblHAL board map mks_dlc32_max_1_0_map.h
//    https://github.com/grblHAL/ESP32/blob/master/main/boards/mks_dlc32_max_1_0_map.h
//
// Not used on purpose: GPIO35 (spindle enable on V1.0, reportedly a driver DIAG on V1.2),
// GPIO19/20 (A-axis socket; the ESP32-S3 native USB pins), strapping pins 0/3/45/46.

#define MURAL_HAS_TMC_UART 0

constexpr int LEFT_STEP_PIN = 7;    // Y socket, Y1-MOTOR connector (Y1/Y2 are paralleled)
constexpr int LEFT_DIR_PIN = 6;
constexpr int RIGHT_STEP_PIN = 5;   // Z socket, Z-MOTOR connector
constexpr int RIGHT_DIR_PIN = 4;

constexpr int MOTOR_ENABLE_PIN = 8;   // Shared, active LOW (verify at bring-up)

// Both flipped vs FluidNC, as upstream found necessary for the MKS DLC32 V2.1 with the same
// standalone TMC2209 stepsticks (upstream commit ed37c5d). Assumed, not yet verified on the MAX:
// flip one if that motor runs backwards.
constexpr bool LEFT_DIR_INVERTED = false;
constexpr bool RIGHT_DIR_INVERTED = true;

// Laser TTL output, "Laser 1" XH2.54-3P connector: use pins S and G only. Pin V is 12-24 V VIN
// and would destroy the servo; take the servo's 5V/GND from an endstop header instead.
#ifndef PEN_SERVO_PIN
#define PEN_SERVO_PIN 2
#endif
// Set to 1 if bring-up shows the TTL output stage inverts the signal (pen.cpp then sends the
// complementary duty).
#ifndef MURAL_PEN_SERVO_INVERTED
#define MURAL_PEN_SERVO_INVERTED 0
#endif

// J17 (4-pin XH beside the RJ11 port; back silkscreen "5V GND TX RX", the RJ11 UART1 lines):
// TX = GPIO17 -> SDA, RX = GPIO18 -> SCL. J17 supplies 5 V: check the OLED's pull-ups first.
constexpr int I2C_SDA_PIN = 17;
constexpr int I2C_SCL_PIN = 18;

// Onboard TF slot, 4-bit SDMMC (sdcard_sdmmc.cpp instead of the SPI code in sdcard.cpp).
#define MURAL_SD_SDMMC 1
constexpr int SD_MMC_CLK_PIN = 13;
constexpr int SD_MMC_CMD_PIN = 14;
constexpr int SD_MMC_D0_PIN = 12;
constexpr int SD_MMC_D1_PIN = 11;
constexpr int SD_MMC_D2_PIN = 47;
constexpr int SD_MMC_D3_PIN = 21;
constexpr int SD_DETECT_PIN = 10;           // card-detect switch (verify polarity at bring-up)
constexpr bool SD_DETECT_ACTIVE_LOW = true;

constexpr int BUZZER_PIN = 42;   // BEEPER header; used by the bring-up firmware only

// Compile-time check of the pin map: no pin used twice, none on the ESP32-S3's flash/PSRAM pins
// (26-32) or on pins that don't exist (22-25, above 48).
namespace dlc32max_pin_check {
constexpr int PINS[] = {LEFT_STEP_PIN, LEFT_DIR_PIN, RIGHT_STEP_PIN, RIGHT_DIR_PIN, MOTOR_ENABLE_PIN,
                        PEN_SERVO_PIN, I2C_SDA_PIN, I2C_SCL_PIN, SD_MMC_CLK_PIN, SD_MMC_CMD_PIN,
                        SD_MMC_D0_PIN, SD_MMC_D1_PIN, SD_MMC_D2_PIN, SD_MMC_D3_PIN, SD_DETECT_PIN,
                        BUZZER_PIN};
constexpr int N = sizeof(PINS) / sizeof(PINS[0]);
constexpr bool usable(int p) { return p >= 0 && p <= 48 && !(p >= 22 && p <= 32); }
constexpr bool allUsable(int i) { return i >= N || (usable(PINS[i]) && allUsable(i + 1)); }
constexpr bool differsFrom(int i, int j) { return j >= N || (PINS[i] != PINS[j] && differsFrom(i, j + 1)); }
constexpr bool allDistinct(int i) { return i >= N || (differsFrom(i, i + 1) && allDistinct(i + 1)); }
static_assert(allUsable(0), "MKS DLC32 MAX: pin on ESP32-S3 flash/PSRAM or nonexistent pin");
static_assert(allDistinct(0), "MKS DLC32 MAX: pin used twice");
}

// Bot mass and centre of mass for the kinematic model (see docs/dlc32-max.md, "Bot mass and
// balance"). Estimates: upstream 0.55 kg, plus 2 x (0.36 - ~0.13) = ~0.46 kg for the builder's
// 360 g NEMA17s instead of pancakes, ~0.04 kg for the bigger board and two stepsticks, ~0.02 kg
// of extra enclosure. The bigger board and the 30 mm longer bay sit above the pulley axes, moving
// the centre of mass ~12 mm up vs upstream: ~2 mm ABOVE the axes (negative). The motors are
// coaxial with the pulleys, so their extra weight barely moves it (~-1.7 mm, kept at -2.0).
// Refine both by weighing the finished bot.
#define MURAL_BOT_MASS_KG 1.07
#define MURAL_AXES_TO_CENTER_OF_MASS_MM -2.0

#else
#error "No board selected. Build with a PlatformIO env from platformio.ini (e.g. pio run -e fluidnc)."
#endif

// Optional capabilities. A board block above overrides these where it differs from upstream Mural.
#ifndef MURAL_PEN_SERVO_INVERTED
#define MURAL_PEN_SERVO_INVERTED 0   // 1: the board's servo output stage inverts the signal
#endif
#ifndef MURAL_SD_SDMMC
#define MURAL_SD_SDMMC 0             // 1: SD card on 4-bit SDMMC (SD_MMC_*_PIN), 0: SPI (SD_*_PIN)
#endif
#ifndef MURAL_BOT_MASS_KG
#define MURAL_BOT_MASS_KG 0.55                   // [kg]
#endif
#ifndef MURAL_AXES_TO_CENTER_OF_MASS_MM
#define MURAL_AXES_TO_CENTER_OF_MASS_MM 10.0     // [mm], negative = above the pulley axes
#endif

#endif
