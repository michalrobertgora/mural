# Building Mural with the MKS DLC32 MAX

This fork adds support for the Makerbase **MKS DLC32 MAX** controller board (ESP32-S3, 8 MB flash), as a third option next to upstream's "TMC2209 Pen/Laser FluidNC" and MKS DLC32 V2.1 builds. The V2.1 is a different board (classic ESP32, steppers driven through a shift register); don't use its build for the MAX. Everything else follows the upstream [getmural.me](https://getmural.me) docs and the [BOM](../BOM.md).

> Status: the firmware builds; the pin map comes from Makerbase's V1.0 pin sheet. Items marked **(verify)** are confirmed on a V1.2 board with the bring-up firmware (see below).

## What's different from the upstream BOM

| Upstream | DLC32 MAX build |
|---|---|
| TMC2209 Pen/Laser FluidNC controller | MKS DLC32 MAX + **2× TMC2209 stepstick** drivers (V2.0-style, with heatsinks) |
| Pancake NEMA17 | Any NEMA17 works. Longer bodies stick out of the front, clear of the enclosure, but add weight (see *Bot mass*) |
| `bottom.stl`, `cover.stl` | `cad/out/bottom_dlc32max.stl`, `cad/out/cover_dlc32max.stl`. They are 30 mm longer, with new board bosses, side openings for DC + USB-B and microSD, and the top-wall USB-C slot closed. Regenerate with `uv run cad/enclosure.py` |
| USB-C PD trigger module, PD clamp, 100 W USB-C supply | **Not needed.** Use a 24 V (12–24 V), ≥ 2 A power brick with a 5.5 × 2.1 mm barrel plug, plugged straight into the board's DC jack. 24 V gives NEMA17s more torque at speed. Don't print the PD clamp |
| — | JST-XH 2.54 mm 4-pin lead for the OLED (or a 4-wire dupont lead with one end cut off and crimped into an XH housing) |

## Board setup

### Drivers
Put the TMC2209 modules in the **Y** and **Z** sockets, oriented as printed on the board (EN pin to the "EN" silkscreen). **Never plug or unplug drivers or motors with power on.** The X and A sockets stay empty. The A socket would use the ESP32-S3's native USB pins.

### Microstepping DIP switches (both used sockets)
The firmware assumes **1/8 microstepping**, which on a TMC2209 is MS1 = MS2 = low. Set the socket's M0 (MS1) and M1 (MS2) switches to the position that ties them low, and leave M2 unused. The bring-up firmware checks this: one commanded revolution must be exactly one shaft turn.

### Driver current (Vref)
The TMC2209 runs standalone, so the firmware does not set current over UART. Turn the module's potentiometer while measuring between its centre and GND:
- Upstream runs pancake motors at about 0.7 A RMS. On common 0.11 Ω-sense modules, Irms ≈ 0.71 × Vref, so **Vref ≈ 1.0 V**.
- For bigger motors, aim for about 70 % of the motor's rated current: Vref ≈ 0.7 × I_rated / 0.71. Example: a 1.5 A motor needs Vref ≈ 1.5 V.

## Wiring

| What | Where on the DLC32 MAX | Notes |
|---|---|---|
| Left motor | **Y1-MOTOR** (Y socket) | Y1 and Y2 are in parallel; use Y1 |
| Right motor | **Z-MOTOR** (Z socket) | |
| Servo signal (orange/yellow) | **Laser 1** connector (XH2.54-3P), pin **S** | Laser TTL, GPIO 2. Don't connect pin **V**: that's 12–24 V and would destroy the servo |
| Servo GND (brown) | Laser 1 pin **G**, or any endstop G | |
| Servo +5V (red) | the **5V** pin of an unused endstop header (Probe or A-) | **(verify)** that the 5V rail handles the MG90S (≈0.7 A stall) |
| OLED | **J17**: the white 4-pin XH header next to the RJ11 port, labelled `5V GND TX RX` on the back of the board. Wire J17 **5V → VCC**, **GND → GND**, **TX → SDA** (GPIO 17), **RX → SCL** (GPIO 18) | J17 carries the same UART1 lines as the RJ11 port, so leave RJ11 empty. The RJ11 jack faces the side wall, and an RJ11 plug doesn't fit there. Run the lead under the screen holder. On the OLED end, solder the wires or use right-angle pins: a straight dupont housing hits the endstop headers below it. Before the first power-up, see the 5 V check below |
| Power | 24 V (12–24 V) brick → 5.5 × 2.1 mm barrel plug → **DC jack**, through the side opening | The board's USB port does **not** power the board, so 12–24 V must be present even for flashing. The board's own regulators supply the OLED, servo and drivers' logic |
| SD card | onboard TF slot | FAT32, 4–16 GB recommended. The firmware offers to format it if it can't be mounted |

### Motor connectors

Each motor header (Y1-MOTOR = J29, Z-MOTOR = J30) is labelled **2B 2A 1A 1B**, from left to right. That's with the board component side up, the row of motor headers at the top edge and the DC jack at the bottom left. Source: Makerbase's "MKS DLC32 MAX V1.0_002 PIN" sheet; the manual adds that 1A–1B is one coil and 2A–2B the other.

So the two **left** pins take one coil and the two **right** pins take the other:
1. Find the motor's coil pairs with a multimeter. The two wires of one coil read a few ohms; wires of different coils read open.
2. Put one pair on 2B + 2A and the other on 1A + 1B. Which coil goes where, and the order within a pair, only sets the direction of rotation. The firmware sets that (`LEFT/RIGHT_DIR_INVERTED` in `src/board.h`), or you can swap the two wires of one coil.
3. A coil split across the two halves (for example, one wire on 2A and the other on 1A) makes the motor buzz or jitter instead of turning. That doesn't damage anything if you cut power and fix it.

Many ready-made printer motor cables already have the pairs side by side at the 4-pin end, so they plug straight in. Check with the multimeter anyway.

### Servo connections

All positions below are with the board component side up, motor headers at the top edge. Sources: Makerbase's V1.0_002 pin sheet and bottom silkscreen plot, and the MAX manual.

The servo's 3-pin plug can't go onto a single header. Split its lead: the signal goes to the laser connector, and power goes to an endstop header.

| Servo wire | Board pin | Where |
|---|---|---|
| Orange/yellow (signal) | **TTL** (the manual calls it **S**) on **J4 = laser interface 1**, the small 3-pin XH2.54 on the left edge | Pins from top to bottom: **TTL** (square pad), **GND**, **VIN**. Never use VIN: it carries 12–24 V. J5 below it, the large MR30 laser connector, carries the same signals; don't use it. Also leave J13 above it ("−VIN+") alone |
| Red (+5 V) | **5V** of the **Probe** (J21) or **A−** (J12) endstop header, in the lower row on the right | Endstop header pins from top to bottom: **5V** (square pad), **GND**, **S** |
| Brown (GND) | **GND** of the same endstop header (the middle pin) | |

- **Don't push the servo's plug straight onto an endstop header.** The servo plug is signal / +5V / GND, but the header is 5V / GND / S. Plugged in the wrong way round, the servo gets reverse polarity.
- **Before connecting the signal wire**, power the board and measure TTL against GND. It should read near 0 V, and never more than 5 V. If you see 12–24 V, don't connect the servo; report it.
- **Fitting the horn:** as in upstream's assembly video, with the main firmware flashed press "Park Servo" in the web UI's Tools, then fit the horn. The servo code is upstream's, unchanged. Don't run the bring-up servo test with the horn fitted: its sweep isn't limited to the arm's real range.
- **(verify)** that the 5V rail copes with the MG90S, which draws about 0.7 A when stalled. If the board resets or Wi-Fi drops when the servo moves, power the servo from a separate 5 V supply, with its GND joined to the board's GND.

### OLED on J17

J17 is the white 4-pin XH2.54 header at the bottom edge, next to the RJ11 port. Its pins run up from the board edge (the square pad is nearest the edge): **5V**, **GND**, **TX** (GPIO 17), **RX** (GPIO 18). The labels are on the back of the board.

| J17 pin | OLED pin |
|---|---|
| 5V (at the board edge) | VCC |
| GND | GND |
| TX, GPIO 17 | **SDA** |
| RX, GPIO 18 (furthest from the edge) | **SCL** |

0.91" OLED modules don't agree on pin order (GND-VCC-SCL-SDA is common, but not universal), so wire by the labels on your module, not by position. A straight-through 4-wire lead is usually wrong. If SDA and SCL end up swapped, nothing breaks: the bring-up firmware scans both ways round and reports it.

### OLED on 5 V: check the module first

J17 supplies 5 V, and the board has no 3.3 V pin on any header. The 0.91" OLED modules have their own 3.3 V regulator, so 5 V on VCC is fine. Their I2C pull-up resistors are another matter: they connect either to the regulated 3.3 V or to VCC, depending on the module. The ESP32-S3's pins are rated for 3.3 V, not 5 V.

Before connecting SDA/SCL to the board, power the module alone from 5 V and measure SDA and SCL against GND:
- **about 3.3 V** (or 0 V if the module has no pull-ups): fine, wire it up;
- **about 5 V**: the pull-ups go to VCC, so don't connect SDA/SCL to the board yet. Remove the module's two I2C pull-up resistors (usually 4.7 kΩ, marked `472` or `103`, next to the pins). Then add 4.7 kΩ pull-ups from SDA and SCL to a 3.3 V point on the board. Find one with a multimeter: the test points TP2/TP3, or the 3V3 pin of the ESP32 module. The ESP32's internal pull-ups alone are too weak at the 400 kHz the OLED library uses.

## Flashing (Windows, macOS, Linux)

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js 20+, and the CH340 USB driver (Windows).

```sh
uv tool install platformio
pio run -e mks_dlc32max_bringup -t upload -t monitor    # 1) hardware test, see below
pio run -e mks_dlc32max -t upload                       # 2) Mural firmware
pio run -e mks_dlc32max -t uploadfs                     # 3) web UI filesystem
```

If upload doesn't start, hold **BOOT**, tap **RESET**, release BOOT, and retry.

## Bring-up firmware

`mks_dlc32max_bringup` tests every pin in `src/board.h` and prints a numbered report at 115200 baud: buzzer, enable polarity, each motor turning exactly one revolution and back, servo (normal and inverted signal), SD mount with a write/read test, and an OLED I2C scan. Steps marked **OBSERVE** need you to watch or listen. Afterwards, a menu lets you re-run single steps. If anything differs, the fix is a value in the `MURAL_BOARD_MKS_DLC32MAX` block of `src/board.h`.

## Bot mass and balance

The kinematic model uses two build-dependent values from `src/board.h` (`MURAL_BOT_MASS_KG` and `MURAL_AXES_TO_CENTER_OF_MASS_MM` in the DLC32 MAX block):

- `MURAL_BOT_MASS_KG` is used for belt-stretch compensation. The default is **1.07 kg**: upstream's 0.55 kg, plus about 0.46 kg for two 360 g NEMA17s instead of the ~130 g pancakes, 0.04 kg for the bigger board and drivers, and 0.02 kg of extra plastic. Weigh your finished bot, including the pen, and enter the real value.
- `MURAL_AXES_TO_CENTER_OF_MASS_MM` is the distance from the line through both pulley axes down to the centre of mass. Upstream uses +10 mm. The board bay sits *above* the axes, and the heavier board plus the 30 mm longer bay move the centre of mass up by about 12 mm, so the default is **−2 mm**. This comes from CAD centroids and estimated part masses. Heavier motors barely change it: they're coaxial with the pulleys, so their weight sits on the axis line.

**Watch out:** a centre of mass close to, or above, the belt tangent points makes the bot top-heavy, so it tilts more under pen drag. If drawings show tilt-related distortion:

1. Add a counterweight low in the bottom part, below the pulleys. For example, 50–100 g of steel or lead tape in the lower corners.
2. Re-estimate the value. Hang the bot from a single pin at the pen position and see whether the top swings forward or back.
3. Adjust `MURAL_AXES_TO_CENTER_OF_MASS_MM` to match.

Heavier motors don't change the balance much: they sit on the pulley axis.
