# Enclosure for the MKS DLC32 MAX

`enclosure.py` generates the printed parts that change for the DLC32 MAX build. It reads them from the upstream `STLs/fluidnc/Mural v2 fluidnc.step` (the FluidNC variant), so every upstream feature is kept.

```sh
uv run cad/enclosure.py     # first run parses the 40 MB STEP (~2 min), then it's cached in cad/.cache
```

Outputs go to `cad/out/`:

| File | What |
|---|---|
| `bottom_dlc32max.stl` | Replaces upstream `bottom.stl`. The board bay is 30 mm longer, the old controller standoffs are gone, the old USB-C/slot openings in the side port panel are filled, and it has 4 new M3 heat-set-insert bosses on the 92 × 62 mm pattern (same boss size as upstream) |
| `cover_dlc32max.stl` | Replaces upstream `cover.stl`. It's 30 mm longer to match, with two openings in the +x wall (DC barrel plug + USB-B, and microSD), a pocket under the top over the two driver heatsinks, and the top-wall slot of the unused PD clamp filled |
| `dlc32max_envelope.stl` | The board envelope model used for the interference check (not for printing) |
| `preview_*.png` | Renders. All views are correctly handed (nothing mirrored). `preview_front_no_cover.png` labels every connector, so you can compare it with the real board |
| `report.txt` | Dimensions, board hole positions, opening and driver positions, and the PASS/FAIL interference report |

All other printed parts (motor carriers, pen, belt loops, gear, screen holder, spacer) are unchanged. Print them from the upstream 3MF files. The **PD clamp isn't needed**: there's no USB-C PD trigger. A 12–24 V supply plugs straight into the board's DC jack through the side opening.

## What it does

1. **Stretch.** Cut the bottom and cover at the featureless plane z = −25 mm and move everything above it up 30 mm: the top corner posts and the top wall. The gap is filled with the extruded cross-section.
2. **Bottom.** Clear the old controller's standoffs and edge supports within the new board footprint, fill the old port panel's openings, then add the new bosses.
3. **Cover.** Fill the PD clamp's slot in the top wall and its pocket in the front wall, by extruding the plain wall profile next to it. Then trim the ledge beside the motor connectors, cut the +x wall openings (open at the bottom edge, so the cover drops over plugged cables), and cut the heatsink pocket.
4. **Check.** Build an envelope of the board, the stepstick drivers with heatsinks, the connectors, the plugs in the DC jack and USB-B, the OLED's plug on J17 and its lead's run to the OLED, and cable keep-outs. Intersect it with the new parts and every other upstream component (servo, OLED and its pin header, screen holder). It must find no overlap and at least 0.5 mm clearance.

## Board placement

The board lies flat, component side up, with its 100 mm side running up the wall. Seen from the front (facing the bot on the wall):

- the **DC jack / USB-B / microSD / RJ11 edge** faces the wall on your **left** (+x);
- the **motor-connector edge** faces the wall on your **right** (−x);
- the **spindle/laser terminals** are at the top, and the **ESP32 module** is at the bottom, just above the servo;
- the drivers go in the **Y and Z sockets**, as the firmware expects. X would also fit; A uses the ESP32-S3 USB pins;
- the OLED connects to **J17**, the 4-pin header beside the RJ11 port. Its lead runs under the screen holder. The RJ11 port itself stays empty: a plug doesn't fit between it and the wall.

## Source of the board model

Component positions are the silkscreen outlines from Makerbase's KiCad top-side plot, `MKS DLC32 MAX V1.0_002 TOP.pdf` in [`hardware.rar`](https://github.com/makerbase-mks/MKS-DLC32/tree/main/MKS--DLC32-MAX-main/firmware). They were read from the PDF's vector data, at 1:1 scale, to about ±0.1 mm. Heights are datasheet values, except the heatsink (28 mm from the PCB underside) and the fuse (20 mm), which were measured with calipers.

The board → enclosure mapping in `board_to_xyz` is a rotation. An assertion stops the script if it ever mirrors the board. (The first version did mirror it. The holes are symmetric, so the PCB still fit, but every connector opening and the heatsink pocket landed in the wrong place.)

## Adjusting

Every dimension is a constant at the top of the script:
- `BOARD_X0` and `BOARD_Z0` set the board position;
- `STRETCH_DZ` sets how much longer the bay is;
- `ENVELOPE_BLOCKS`, `DRIVER_SOCKETS_U` and `STEPSTICK` hold the component sizes;
- `WALL_OPENINGS` sets the +x wall openings (board-u span and top height).
