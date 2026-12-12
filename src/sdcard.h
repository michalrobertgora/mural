#ifndef SdCard_h
#define SdCard_h
#include <FS.h>
#include "display.h"

// Mounts the SD card that stores drawing commands, blocking on the boot
// screen until it succeeds. Halts forever (screen shows "NO CARD") if no
// card is detected, or if it still can't be formatted/mounted after the
// on-screen countdown.
void initSdCardOrHalt(Display *display);

// The mounted card. Use these instead of the SD global: on boards with an SDMMC slot
// (MURAL_SD_SDMMC in board.h) the card is SD_MMC, and SD is never mounted.
fs::FS &sdFs();
uint64_t sdTotalBytes();
uint64_t sdUsedBytes();

#endif
