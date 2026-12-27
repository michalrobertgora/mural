// Hardware bring-up firmware for the MKS DLC32 MAX (build env: mks_dlc32max_bringup).
//
// Waits for a menu key over serial (115200 baud); 'a' runs every test in sequence and prints a
// numbered report. Steps marked OBSERVE need a human to watch/listen; paste the serial log into
// the bring-up ticket. Nothing moves until a key is sent: once the servo horn and belts are
// fitted, an unattended sweep on every reset can drive the arm into the enclosure.
//
// It deliberately uses raw GPIO / LEDC / SD_MMC / Wire instead of the Mural modules, so it tests
// the *pins in board.h* and nothing else.

#include <Arduino.h>
#include <SD_MMC.h>
#include <Wire.h>
#include <Adafruit_SSD1306.h>
#include "../board.h"

#if !defined(MURAL_BOARD_MKS_DLC32MAX)
#error "The bring-up firmware is written for the MKS DLC32 MAX: pio run -e mks_dlc32max_bringup"
#endif

namespace {

constexpr const char *BOARD_NAME = "MKS DLC32 MAX";
constexpr int STEPS_PER_REV = 200 * MICROSTEPS;  // 1/8 microstepping: DIP MS1 = MS2 = low
constexpr int SERVO_LEDC_CHANNEL = 4;
constexpr int SERVO_LEDC_BITS = 14;
constexpr int SERVO_FREQ = 50;

int stepNo = 0;

void header(const char *title) {
    stepNo++;
    Serial.printf("\n==== STEP %d: %s ====\n", stepNo, title);
}

void observe(const char *what) { Serial.printf("  OBSERVE: %s\n", what); }

void result(bool ok, const char *what) { Serial.printf("  %s: %s\n", ok ? "PASS" : "FAIL", what); }

void setEnable(bool enabled) {
    digitalWrite(MOTOR_ENABLE_PIN, enabled ? LOW : HIGH);  // active LOW, like the Mural firmware
}

void beep(int ms) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(ms);
    digitalWrite(BUZZER_PIN, LOW);
}

void stepMotor(int stepPin, int dirPin, bool dirLevel, int steps, int periodUs) {
    digitalWrite(dirPin, dirLevel ? HIGH : LOW);
    delayMicroseconds(50);
    for (int i = 0; i < steps; i++) {
        digitalWrite(stepPin, HIGH);
        delayMicroseconds(5);
        digitalWrite(stepPin, LOW);
        delayMicroseconds(periodUs - 5);
    }
}

// --------------------------------------------------------------------------------------------
void testPinMap() {
    header("Pin map (board.h)");
    Serial.printf("  board: %s\n", BOARD_NAME);
    Serial.printf("  left  STEP=%d DIR=%d (inverted=%d)   right STEP=%d DIR=%d (inverted=%d)   EN=%d (active LOW)\n",
                  LEFT_STEP_PIN, LEFT_DIR_PIN, LEFT_DIR_INVERTED, RIGHT_STEP_PIN, RIGHT_DIR_PIN,
                  RIGHT_DIR_INVERTED, MOTOR_ENABLE_PIN);
    Serial.printf("  servo=%d (inverted=%d)  I2C SDA=%d SCL=%d  buzzer=%d  SD detect=%d\n", PEN_SERVO_PIN,
                  MURAL_PEN_SERVO_INVERTED, I2C_SDA_PIN, I2C_SCL_PIN, BUZZER_PIN, SD_DETECT_PIN);
    Serial.printf("  chip: %s, flash %u MB, free heap %u\n", ESP.getChipModel(),
                  (unsigned)(ESP.getFlashChipSize() / (1024 * 1024)), (unsigned)ESP.getFreeHeap());
    result(true, "pin map printed");
}

void testBuzzer() {
    header("Buzzer");
    for (int i = 0; i < 3; i++) {
        beep(120);
        delay(150);
    }
    observe("three short beeps (only if a buzzer is plugged into BEEPER)");
}

void testEnable() {
    header("Stepper enable polarity");
    observe("try turning each motor shaft by hand during the next 8 s");
    setEnable(true);
    Serial.println("  4 s: motors should be ENABLED (shaft hard to turn, holds position)");
    delay(4000);
    setEnable(false);
    Serial.println("  4 s: motors should be DISABLED (shaft turns freely)");
    delay(4000);
    setEnable(true);
    observe("if it was the other way round, the enable is active HIGH: report it, the firmware assumes LOW");
}

void testMotor(const char *name, int stepPin, int dirPin, bool dirInverted) {
    char title[64];
    snprintf(title, sizeof(title), "%s motor", name);
    header(title);
    setEnable(true);
    Serial.printf("  1 rev 'extend' direction (DIR=%d), pause, 1 rev back\n", dirInverted ? 1 : 0);
    stepMotor(stepPin, dirPin, dirInverted, STEPS_PER_REV, 1250);
    delay(500);
    stepMotor(stepPin, dirPin, !dirInverted, STEPS_PER_REV, 1250);
    char what[160];
    snprintf(what, sizeof(what),
             "the %s motor turns exactly ONE full turn one way, then back (half a turn => DIP is 1/16;"
             " two turns => 1/4). Note which way it turned first.", name);
    observe(what);
}

void testLeftMotor() { testMotor("LEFT", LEFT_STEP_PIN, LEFT_DIR_PIN, LEFT_DIR_INVERTED); }
void testRightMotor() { testMotor("RIGHT", RIGHT_STEP_PIN, RIGHT_DIR_PIN, RIGHT_DIR_INVERTED); }

void servoWrite(int angle, bool inverted) {
    // Same mapping as ESP32Servo defaults: 0..180 deg -> 544..2400 us
    int us = 544 + (2400 - 544) * angle / 180;
    uint32_t maxDuty = (1u << SERVO_LEDC_BITS) - 1;
    uint32_t duty = (uint32_t)((uint64_t)us * maxDuty / 20000);
    ledcWrite(SERVO_LEDC_CHANNEL, inverted ? maxDuty - duty : duty);
}

void servoSweep(bool inverted) {
    const int seq[] = {70, 90, 40, 90, 70};
    for (int a : seq) {
        servoWrite(a, inverted);
        delay(700);
    }
}

void servoAttach() {
    ledcSetup(SERVO_LEDC_CHANNEL, SERVO_FREQ, SERVO_LEDC_BITS);
    ledcAttachPin(PEN_SERVO_PIN, SERVO_LEDC_CHANNEL);
}

// One pass only, so the human can tell which signal polarity moves the servo.
void testServoPass(bool inverted) {
    header(inverted ? "Pen servo, pass B only (inverted signal)" : "Pen servo, pass A only (normal signal)");
    servoAttach();
    servoSweep(inverted);
    observe("did the servo make four clean moves (70 -> 90 -> 40 -> 90 -> 70)?");
}

void testServo() {
    header("Pen servo");
    servoAttach();
    Serial.println("  A) normal signal: 70 -> 90 -> 40 -> 90 -> 70 deg");
    servoSweep(false);
    delay(800);
    Serial.println("  B) inverted signal: same sweep");
    servoSweep(true);
    servoWrite(70, MURAL_PEN_SERVO_INVERTED);
    observe("which pass (A or B) made the servo sweep smoothly? B only => set MURAL_PEN_SERVO_INVERTED 1");
}

void testSd() {
    header("SD card");
    pinMode(SD_DETECT_PIN, INPUT_PULLUP);
    delay(2);
    int level = digitalRead(SD_DETECT_PIN);
    Serial.printf("  card-detect GPIO%d reads %s (board.h expects %s when a card is inserted)\n",
                  SD_DETECT_PIN, level ? "HIGH" : "LOW", SD_DETECT_ACTIVE_LOW ? "LOW" : "HIGH");

    SD_MMC.setPins(SD_MMC_CLK_PIN, SD_MMC_CMD_PIN, SD_MMC_D0_PIN, SD_MMC_D1_PIN, SD_MMC_D2_PIN, SD_MMC_D3_PIN);
    bool mounted = SD_MMC.begin("/sd", false, false);
    Serial.printf("  SDMMC 4-bit mount: %s\n", mounted ? "ok" : "failed");
    if (!mounted) {
        SD_MMC.end();
        mounted = SD_MMC.begin("/sd", true, false);
        Serial.printf("  SDMMC 1-bit mount: %s%s\n", mounted ? "ok" : "failed",
                      mounted ? "  (=> D1..D3 wiring differs from board.h)" : "");
    }
    if (!mounted) {
        result(false, "mount (card inserted? FAT32? 4-16 GB recommended)");
        return;
    }
    Serial.printf("  card: %llu MB, type %d\n", SD_MMC.cardSize() / (1024 * 1024), SD_MMC.cardType());
    File f = SD_MMC.open("/bringup.txt", "w");
    bool wrote = f && f.print("mural bring-up\n") > 0;
    if (f) f.close();
    f = SD_MMC.open("/bringup.txt", "r");
    bool read = f && f.readString().startsWith("mural");
    if (f) f.close();
    SD_MMC.remove("/bringup.txt");
    result(wrote && read, "write + read back a test file");
}

// Idle I2C lines must read HIGH. With the internal pull-up off, a HIGH reading
// means something external (the OLED module or the board) pulls the line up.
void reportI2cLines() {
    const int pins[] = {I2C_SDA_PIN, I2C_SCL_PIN};
    for (int pin : pins) {
        pinMode(pin, INPUT);
        delay(5);
        int floating = digitalRead(pin);
        pinMode(pin, INPUT_PULLUP);
        delay(5);
        int pulled = digitalRead(pin);
        pinMode(pin, INPUT);
        Serial.printf("  GPIO%d: %s without internal pull-up, %s with it%s\n", pin, floating ? "HIGH" : "LOW",
                      pulled ? "HIGH" : "LOW", pulled ? "" : "  <= held LOW by something");
    }
}

bool scanI2c(int sda, int scl, uint8_t *found) {
    Wire.end();
    if (!Wire.begin(sda, scl, 100000)) {
        Serial.println("    Wire.begin failed");
        return false;
    }
    Wire.setTimeOut(20);
    bool any = false;
    for (uint8_t addr = 0x08; addr < 0x78; addr++) {
        if (addr % 16 == 0) Serial.printf("    probing 0x%02X..\n", addr);
        Wire.beginTransmission(addr);
        if (Wire.endTransmission() == 0) {
            Serial.printf("    device at 0x%02X\n", addr);
            if (!any) *found = addr;
            any = true;
        }
    }
    return any;
}

void testOled() {
    header("OLED (I2C scan)");
    reportI2cLines();
    const int pairs[][2] = {{I2C_SDA_PIN, I2C_SCL_PIN}, {I2C_SCL_PIN, I2C_SDA_PIN}};
    for (auto &p : pairs) {
        uint8_t addr = 0;
        Serial.printf("  scan SDA=%d SCL=%d\n", p[0], p[1]);
        if (scanI2c(p[0], p[1], &addr)) {
            bool swapped = p[0] != I2C_SDA_PIN;
            result(!swapped, swapped ? "OLED found only with SDA/SCL swapped => swap I2C_SDA_PIN/I2C_SCL_PIN in board.h"
                                     : "OLED found on board.h pins");
            Adafruit_SSD1306 d(128, 32, &Wire, -1);
            if (d.begin(SSD1306_SWITCHCAPVCC, addr)) {
                d.clearDisplay();
                d.setTextColor(WHITE);
                d.setTextSize(1);
                d.setCursor(0, 0);
                d.print("Mural bring-up OK");
                d.setCursor(0, 16);
                d.print(BOARD_NAME);
                d.display();
                observe("OLED shows 'Mural bring-up OK'");
            }
            return;
        }
    }
    result(false, "no I2C device found (check the OLED lead on J17: 5V-VCC, GND, TX-SDA, RX-SCL)");
}

void runAll() {
    stepNo = 0;
    testPinMap();
    testBuzzer();
    testEnable();
    testLeftMotor();
    testRightMotor();
    testServo();
    testSd();
    testOled();
    Serial.println("\n==== DONE. Paste this whole log into the bring-up ticket. ====");
}

void menu() {
    Serial.println("\nMenu: a=all  b=buzzer  e=enable  l=left motor  r=right motor  s=servo  A/B=servo pass A/B only  d=SD  o=OLED");
}

}  // namespace

void setup() {
    Serial.begin(115200);
    delay(1500);
    pinMode(LEFT_STEP_PIN, OUTPUT);
    pinMode(LEFT_DIR_PIN, OUTPUT);
    pinMode(RIGHT_STEP_PIN, OUTPUT);
    pinMode(RIGHT_DIR_PIN, OUTPUT);
    pinMode(MOTOR_ENABLE_PIN, OUTPUT);
    setEnable(false);
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(BUZZER_PIN, LOW);
    Serial.println("\n\nMural hardware bring-up (nothing moves until you send a key)");
    menu();
}

void loop() {
    if (!Serial.available()) {
        delay(20);
        return;
    }
    char c = Serial.read();
    stepNo = 0;
    switch (c) {
        case 'a': runAll(); break;
        case 'b': testBuzzer(); break;
        case 'e': testEnable(); break;
        case 'l': testLeftMotor(); break;
        case 'r': testRightMotor(); break;
        case 's': testServo(); break;
        case 'A': testServoPass(false); break;
        case 'B': testServoPass(true); break;
        case 'd': testSd(); break;
        case 'o': testOled(); break;
        default: return;
    }
    menu();
}
