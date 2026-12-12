# 08 — HITL: hardware bring-up

**What to build:** The human powers the DLC32 MAX (12–24 V on the barrel jack), flashes the bring-up firmware, watches and listens, then pastes the serial report and a photo of both sides of the board. The agent corrects the profile (enable polarity, TTL polarity, OLED pins, any V1.2 pin differences) and re-runs until every step passes.

**Blocked by:** 05, 06

**Status:** ready-for-human

- [ ] A photo of both board sides is attached or described
- [ ] The bring-up report is pasted, and every step passes
- [ ] The profile is updated with the verified V1.2 facts

## Comments

**2026-11-17 (agent):** The OLED goes on **J17**, the 4-pin XH header beside the RJ11 port: 5V→VCC, GND→GND, TX (GPIO17)→SDA, RX (GPIO18)→SCL. This comes from the back silkscreen and the grblHAL map (UART1 TX 17, RX 18), which matches the profile. Before wiring, measure SDA/SCL on the OLED module powered alone from 5 V. If they read ~5 V, follow the pull-up fix in docs/dlc32-max.md first. Power the board from a 12–24 V brick on the DC jack (no PD trigger).
