#include "sdcard.h"
#include "board.h"

// 4-bit SDMMC card slot (MKS DLC32 MAX). The same contract as the SPI version in sdcard.cpp.
#if MURAL_SD_SDMMC

#include <SD_MMC.h>

namespace {
    constexpr const char *MOUNT_POINT = "/sd";
    constexpr int FORMAT_COUNTDOWN_SECONDS = 10;

    void haltWithNoCard(Display *display) {
        Serial.println("SD card: none detected (or unusable), halting");
        display->showNoCard();
        while (true) {
            delay(1000);
        }
    }

    bool cardDetected() {
        pinMode(SD_DETECT_PIN, INPUT_PULLUP);
        delay(2);
        return digitalRead(SD_DETECT_PIN) == (SD_DETECT_ACTIVE_LOW ? LOW : HIGH);
    }

    bool mount(bool formatIfNeeded) {
        SD_MMC.end();
        if (!SD_MMC.setPins(SD_MMC_CLK_PIN, SD_MMC_CMD_PIN, SD_MMC_D0_PIN, SD_MMC_D1_PIN,
                            SD_MMC_D2_PIN, SD_MMC_D3_PIN)) {
            Serial.println("SD card: SDMMC pin assignment rejected");
            return false;
        }
        return SD_MMC.begin(MOUNT_POINT, false /* 4-bit */, formatIfNeeded);
    }
}

void initSdCardOrHalt(Display *display) {
    // Unlike SPI, the slot has a card-detect switch, so "missing" and "needs formatting" are
    // told apart without probing the card.
    if (!cardDetected()) {
        haltWithNoCard(display);
    }

    if (!mount(false)) {
        Serial.println("SD card: present but not mountable, will format");
        for (int secondsLeft = FORMAT_COUNTDOWN_SECONDS; secondsLeft > 0; secondsLeft--) {
            display->showFormatCountdown(secondsLeft);
            delay(1000);
        }

        display->showFormatting();

        if (!mount(true)) {
            haltWithNoCard(display);
        }
    }
    Serial.printf("SD card: mounted, %llu bytes total, %llu used\n", sdTotalBytes(), sdUsedBytes());
}

fs::FS &sdFs() { return SD_MMC; }
uint64_t sdTotalBytes() { return SD_MMC.totalBytes(); }
uint64_t sdUsedBytes() { return SD_MMC.usedBytes(); }

#endif
