# 08 — HITL: hardware bring-up

**What to build:** The human powers the DLC32 MAX (12–24 V on the barrel jack), flashes the bring-up firmware, watches and listens, then pastes the serial report and a photo of both sides of the board. The agent corrects the profile (enable polarity, TTL polarity, OLED pins, any V1.2 pin differences) and re-runs until every step passes.

**Blocked by:** 05, 06

**Status:** done

- [x] A photo of both board sides is attached or described (not needed: every pin matched board.h)
- [x] The bring-up report is pasted, and every step passes
- [x] The profile is updated with the verified V1.2 facts (no changes needed)

## Comments

**2026-11-17 (agent):** The OLED goes on **J17**, the 4-pin XH header beside the RJ11 port: 5V→VCC, GND→GND, TX (GPIO17)→SDA, RX (GPIO18)→SCL. This comes from the back silkscreen and the grblHAL map (UART1 TX 17, RX 18), which matches the profile. Before wiring, measure SDA/SCL on the OLED module powered alone from 5 V. If they read ~5 V, follow the pull-up fix in docs/dlc32-max.md first. Power the board from a 12–24 V brick on the DC jack (no PD trigger).

**2026-12-12 (agent):** Merged upstream/main (it added the MKS DLC32 V2.1, a different board) and restructured the port to upstream's layout. The bring-up env is now `pio run -e mks_dlc32max_bringup -t upload -t monitor`. "The profile" is now the `MURAL_BOARD_MKS_DLC32MAX` block in `src/board.h`: fix pins, `LEFT/RIGHT_DIR_INVERTED`, `MURAL_PEN_SERVO_INVERTED` and `SD_DETECT_ACTIVE_LOW` there. The enable is assumed active LOW; if the enable step shows otherwise, report it. Both motor directions are already flipped vs FluidNC (`LEFT_DIR_INVERTED = false`, `RIGHT_DIR_INVERTED = true`), because upstream had to flip both for the V2.1 with the same standalone TMC2209 drivers (upstream commit ed37c5d). This is an assumption: if a motor runs backwards, flip it back.

**2026-12-27 (agent):** First flash, on board USB (CH340, COM3) with DC power applied. The chip is an ESP32-S3 (QFN56) rev v0.2 with 8 MB quad flash, matching the env. The stock firmware ("MRGrbl_ESP32 / MKS DLC32 MAX prototype - 4 axes + SoftAP web UI") is backed up locally as `firmware-backup/dlc32max-stock-8MB.bin` (full 8 MB, sha256 a38bcb96b50a08d9f1bf3a05bad2bfcca619d76d97d9e50c9fbb5caffdf07bf0). The folder is excluded from git through .git/info/exclude. To restore: `esptool.py --port COM3 write_flash 0 firmware-backup/dlc32max-stock-8MB.bin`.

Results, motors not yet connected:
- [x] Step 1, pin map: PASS (free heap 366 KB).
- [x] Step 7, SD: PASS. A 32 GB SDHC card (29818 MB, type 3) mounts in 4-bit SDMMC mode, and the write + read-back test works. Card detect GPIO10 reads LOW with the card inserted, as board.h expects. Cards above the manual's 4–16 GB range work.
- [x] Step 8, OLED: PASS. The SSD1306 sits at 0x3C on SDA 17 / SCL 18 (no swap) and shows the test message. Both lines idle HIGH with no internal pull-up, so the module's pull-ups are present. On the first try the module was miswired, and the scan stalled at around 0x40 without ever returning. With the bus in that state, the main firmware's boot-time OLED probe could hang too (follow-up).
- [x] Step 2, buzzer: skipped, no buzzer fitted (not needed).
- [x] Steps 3–5, enable polarity and left/right motor: PASS (human: "everything appears OK", fully assembled, motors on J29/J30). The enable is active LOW and one commanded revolution is one shaft turn (1/8 microstepping). Directions are checked in the main firmware instead (below).
- [x] Step 6, servo: PASS. The servo moves on pass A (normal signal) and does nothing on pass B (inverted), each run on its own with the new `A`/`B` menu keys. The laser TTL output (IO2) is not inverted, so `MURAL_PEN_SERVO_INVERTED` stays 0.

The boot log shows `E esp_core_dump_flash: No core dump partition found!` twice. This is harmless: partitions_8mb.csv has no coredump partition.

**2026-12-27 (agent), later:** In the boot test sequence, the servo sweep (with the horn already fitted at Park Servo = 0°) may have stressed the servo gears: the human suspects they slipped. The bring-up firmware no longer runs anything on reset; it waits for a menu key (`a` = everything). Servo checks from here on go through upstream's unchanged code: the main firmware's Tools > Park Servo and pen calibration.

The main firmware (`mks_dlc32max`) and the LittleFS UI are flashed. Boot log at 9600: OLED found on 17/18 and initialised, SD mounted, steppers initialised, WiFiManager AP "Mural" at 192.168.4.1 (no Wi-Fi saved yet). `nvs_get_blob ... diameter NOT_FOUND` is the expected first-boot message (no pulley diameter saved yet).

SD: the main firmware reports **528 MB total, 89 MB used** on the 32 GB card. The card has a small first FAT partition (it looks like an old Raspberry Pi boot partition), and SD_MMC mounts only that one. It works, but reformatting it as a single FAT32 partition would use the whole card.

Still to check: motor directions, using Tools > Left/Right Motor. Slider +1 = extend (pays out belt: that side of the bot goes down) and −1 = retract. If a motor goes the wrong way, flip `LEFT_DIR_INVERTED` / `RIGHT_DIR_INVERTED` in board.h.

**2026-12-27 (agent), closing:** In the main firmware's original UI on the desk (bot not hung yet), everything works as expected, per the human. Every value in the `MURAL_BOARD_MKS_DLC32MAX` block of `src/board.h` held up, so nothing changed. Moved to 13: confirm the motor directions with the bot hanging (extend lowers that side).
