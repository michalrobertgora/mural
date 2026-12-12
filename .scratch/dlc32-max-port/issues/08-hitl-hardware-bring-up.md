# 08 — HITL: hardware bring-up

**What to build:** The human powers the DLC32 MAX (12–24 V on the barrel jack), flashes the bring-up firmware, watches and listens, then pastes the serial report and a photo of both sides of the board. The agent corrects the profile (enable polarity, TTL polarity, OLED pins, any V1.2 pin differences) and re-runs until every step passes.

**Blocked by:** 05, 06

**Status:** ready-for-human

- [ ] A photo of both board sides is attached or described
- [ ] The bring-up report is pasted, and every step passes
- [ ] The profile is updated with the verified V1.2 facts

## Comments

**2026-11-17 (agent):** The OLED goes on **J17**, the 4-pin XH header beside the RJ11 port: 5V→VCC, GND→GND, TX (GPIO17)→SDA, RX (GPIO18)→SCL. This comes from the back silkscreen and the grblHAL map (UART1 TX 17, RX 18), which matches the profile. Before wiring, measure SDA/SCL on the OLED module powered alone from 5 V. If they read ~5 V, follow the pull-up fix in docs/dlc32-max.md first. Power the board from a 12–24 V brick on the DC jack (no PD trigger).

**2026-12-12 (agent):** Merged upstream/main (it added the MKS DLC32 V2.1, a different board) and restructured the port to upstream's layout. The bring-up env is now `pio run -e mks_dlc32max_bringup -t upload -t monitor`. "The profile" is now the `MURAL_BOARD_MKS_DLC32MAX` block in `src/board.h`: fix pins, `LEFT/RIGHT_DIR_INVERTED`, `MURAL_PEN_SERVO_INVERTED` and `SD_DETECT_ACTIVE_LOW` there. The enable is assumed active LOW; if the enable step shows otherwise, report it. Both motor directions are already flipped vs FluidNC (`LEFT_DIR_INVERTED = false`, `RIGHT_DIR_INVERTED = true`), because upstream had to flip both for the V2.1 with the same standalone TMC2209 drivers (upstream commit ed37c5d). This is an assumption: if a motor runs backwards, flip it back.
