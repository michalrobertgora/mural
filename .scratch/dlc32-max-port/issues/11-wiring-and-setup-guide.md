# 11 — Wiring and setup guide

**What to build:** A short guide to building Mural with the DLC32 MAX, covering:
- a connector-by-connector table:
  - drivers go in the Y and Z sockets; the left motor goes to Y1-MOTOR and the right to Z-MOTOR (X and A stay empty)
  - the servo signal goes to the laser TTL connector's S and G pins
  - the servo's 5 V comes from an endstop header, never from the laser connector's VIN
  - the OLED uses J17 (5V, GND, TX=SDA, RX=SCL), with the 5 V pull-up check
  - power comes from a 12–24 V brick (24 V preferred) straight into the DC barrel jack; no USB-C PD trigger
- DIP settings for 1/8 microstepping on TMC2209
- the Vref value for the chosen steppers
- flashing steps on Windows

**Blocked by:** 08

**Status:** ready-for-agent

- [ ] The guide reflects the V1.2 facts verified at bring-up
- [ ] The flashing instructions have been tested on Windows
