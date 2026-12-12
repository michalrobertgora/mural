# Bill of Materials

Mural can be built with one of two controller boards. Pick a variant, buy the parts in its table, then buy everything in **Common Items**.

This fork adds a third variant, the **MKS DLC32 MAX**. It's a different board from the MKS DLC32 V2.1 below. Setup and wiring: [docs/dlc32-max.md](docs/dlc32-max.md).

## FluidNC Only

| Part | Reference Photo | Qty | Notes |
|---|---|---|---|
| TMC2209 Pen/Laser FluidNC CNC Controller | ![controller](/docs/images/bom/fluidnc-pen-laser.webp) | 1 | |
| USB-C Power Delivery trigger module | ![pd](/docs/images/bom/usbc-pd-trigger.webp) | 1 | |
| 20CM M-F Dupont Wire | ![dupont](/docs/images/bom/dupont-mf-20cm.webp) | 4 | |
| 18AWG wire | ![wire](/docs/images/bom/18awg-wire.webp) | | |

## MKS-DLC32 Only

| Part | Reference Photo | Qty | Notes |
|---|---|---|---|
| MKS DLC32 V2.1 controller board | ![controller](/docs/images/bom/mks-dlc32.webp) | 1 | |
| TMC2209 stepper driver board | ![tmc2209](/docs/images/bom/tmc2209.webp) | 2 | |
| 10CM stepper motor cable | ![steppercable](/docs/images/bom/stepper-cable-10cm.webp) | 2 | |
| USB-C to DC 5.5x2.1mm PD cable | ![pdcable](/docs/images/bom/usbc-dc-pd-cable.webp) | 1 | |
| 20CM F-F Dupont Wire | ![dupont](/docs/images/bom/dupont-mf-20cm.webp) | 4 | |

## MKS-DLC32 MAX Only

| Part | Reference Photo | Qty | Notes |
|---|---|---|---|
| MKS DLC32 MAX controller board | | 1 | ESP32-S3 version, 100 × 70 mm. Not the DLC32 V2.1 |
| TMC2209 stepper driver board | ![tmc2209](/docs/images/bom/tmc2209.webp) | 2 | With heatsinks. Go in the Y and Z sockets |
| 12–24 V power supply, 5.5 × 2.1 mm barrel plug | | 1 | 24 V, ≥ 2 A preferred. Plugs straight into the board's DC jack and replaces the USB-C power supply from Common Items. No PD trigger or PD clamp |
| JST-XH 2.54 mm 4-pin lead | | 1 | For the OLED, from the board's J17 header |

Print `cad/out/bottom_dlc32max.stl` and `cad/out/cover_dlc32max.stl` instead of the upstream bottom and cover.

## Common Items

| Part | Reference Photo | Qty | Notes |
|---|---|---|---|
| Micro SD Card 32GB | ![microsd](/docs/images/bom/microsd-32gb.webp) | 1 | |
| STEPPERONLINE Nema 17 Pancake Stepper Motor 1A 17Ncm | ![nema17](/docs/images/bom/nema17-pancake.webp) | 2 | |
| GT2 Timing Belt Pulley 16 Teeth, 5mm Bore, for 6mm Width Belt | ![pulley](/docs/images/bom/gt2-pulley-16t.webp) | 2 | Make sure you don't use the 20 teeth version from Mural v1 |
| 623ZZ ball bearings | ![bearings](/docs/images/bom/623zz-bearing.webp) | 2 | |
| 3D Printing GT2 Timing Belt, 10m length, 2mm pitch, 6mm width | ![belt](/docs/images/bom/gt2-belt.webp) | 1 roll | |
| MG90S 9g Metal Gear Micro Servo | ![servo](/docs/images/bom/mg90s-servo.webp) | 1 | |
| M3 bolt kit | ![m3](/docs/images/bom/m3-bolt-kit.webp) | | You'll need 6/8/10/12/25 mm bolt lengths |
| Threaded Heat Set Inserts Kit M3x4x5 | ![inserts](/docs/images/bom/m3-heat-inserts.webp) | | |
| M3 thumb screw | ![thumbscrew](/docs/images/bom/m3-thumbscrew.webp) | 1 | |
| 100W USB-C power supply | ![power](/docs/images/bom/usbc-100w-power-supply.webp) | 1 | 60W should be OK as well |
| 10FT USB-C cable | ![cable](/docs/images/bom/usbc-cable-10ft.webp) | 1 | |
| 0.91 Inch I2C OLED Display Module | ![oled](/docs/images/bom/oled-display.webp) | 1 | |
| Thumbtacks | ![tacks](/docs/images/bom/thumbtacks.webp) | | |
| Crayola Ultra Washable Markers, Black | ![black markers](/docs/images/bom/crayola-markers-black.webp) | 1 pack | |
| Crayola Ultra Washable Markers, Multicolor | ![color markers](/docs/images/bom/crayola-markers-multicolor.webp) | 1 pack | For the upcoming multi-color update |
