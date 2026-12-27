# 10 — HITL: print and fit

**What to build:** The human prints the generated parts, test-fits the DLC32 MAX, drivers, motors, servo and OLED, and reports any misfit, with caliper measurements where possible. The agent adjusts the parameters and regenerates the parts until everything fits.

**Blocked by:** 09

**Status:** ready-for-human

- [ ] The board mounts on the bosses with M3 inserts
- [ ] The cover closes over the drivers, heatsinks and connectors
- [ ] The motors fit their carriers without colliding with anything

## Comments

**2026-11-17, first print (human):** The PCB fits the bosses and the outer dimensions are fine. But almost no port openings were present or in the right place, the upstream USB-C openings were still there, and the heatsink pocket didn't line up.

**2026-11-17, fix (agent):** The root cause was that `board_to_xyz` mirrored the board. The hole pattern is symmetric, so the PCB fit, but every component was reflected. Fixed:
- mapping is now `z = BOARD_Z0 + 100 - u`, with an assertion against mirroring;
- component outlines are taken from the vector data of Makerbase's KiCad top plot (hardware.rar), not eyeballed;
- the old port panel's USB-C slot and second slot are filled;
- +x wall openings: DC + USB-B at z -12.5..19.5 and microSD at z -37.9..-21.1, both open at the bottom edge;
- the stretch is now 32 mm, because at 30 mm the Y heatsink hits the PD clamp.

Placement as seen from the front: the DC/USB/SD edge faces the wall on your left, the motor connectors face the wall on your right, the spindle terminals are at the top, and the ESP32 is at the bottom. The drivers stay in Y and Z (no firmware change). The check passes. Reprint the bottom and the cover.

**2026-11-17, no PD trigger (agent):** The human doesn't have the USB-C PD trigger, so power is now a 12–24 V brick straight into the DC jack. Enclosure changes:
- the PD clamp, its plate and the PD board are dropped from the check;
- the clamp's slot in the cover's top wall (which held the USB-C hole) and its pocket in the front wall are filled with the plain wall profile;
- the stretch is back to 30 mm (the 32 mm was only for the clamp);
- the X socket would now fit too, but the drivers stay in Y/Z.

OLED: J17 (back silkscreen `5V GND TX RX`, the same UART1 lines as RJ11) takes an XH 4-pin plug from the top. The plug and the lead's run under the screen holder to the OLED header are now in the check. Check passes. Reprint the cover; the bottom changed only by the 2 mm shorter stretch, so reprint it too if you already printed the 32 mm version.

**2026-12-27 (human, via agent):** First assembly. The generated enclosure has **no openings for the two NEMA17 motor cables**: they have to get from the motors to J29 (Y1-Motor) and J30 (Z-Motor) on the board's top edge. The human cut a temporary hole for this prototype. Fix in the generator (ticket 09's script): add a cable opening (or one per motor) near the motor-header edge, sized for a 4-wire XH2.54/PH2.0 plug to pass through. Ask the human where the temporary hole ended up, and measure it, before choosing the position.
