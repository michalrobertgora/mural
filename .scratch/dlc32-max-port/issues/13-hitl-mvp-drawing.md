# 13 — HITL: MVP drawing on a wall

**What to build:** The human flashes the full firmware and filesystem, joins WiFi through the captive portal, and draws a sample SVG on a wall from the web UI. Distortion is not visibly worse than upstream.

**Blocked by:** 08, 10, 11, 12

**Status:** ready-for-human

- [x] Full firmware and filesystem are flashed on the DLC32 MAX (2026-12-27)
- [x] The WiFi portal works and the UI is reachable (2026-12-27, on the desk)
- [ ] A sample SVG is drawn end to end

## Comments

**2026-12-27 (agent):** Bring-up (08) is done and the main firmware + UI work on the desk. Before the first drawing, with the bot hanging: check that Tools > Left/Right Motor +1 (extend) lowers that side. If it doesn't, flip `LEFT_DIR_INVERTED` / `RIGHT_DIR_INVERTED` in `src/board.h`. The servo is fine: Park Servo matches the horn position (checked 2026-12-27 after the early sweep). The SD card shows only a 528 MB partition: reformat it as one FAT32 partition for the full 32 GB.
