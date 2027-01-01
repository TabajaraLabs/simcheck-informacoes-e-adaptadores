# SIMCHECK serial module (INN-8448-11, PCB-DF-792, VER B)

*[Versão em português](LEIA-ME_modulo_serial_v1.04.md)*

Version 1.04 - 1 January 2027 - Tabajara Labs

![the original module, closed](fotos/modulo_fechado.jpg)

This module does two things: it connects SIMCHECK to a PC through a serial port, and it stores the TEST SETUP. The PC side is the [SIMCHECK Link](../programa_pc) program.

Worked out from photos of both sides of the board, ROM 2.54 and Appendix I of the manual. **The GAL16V8 in place of the PEEL worked on a real unit on 1 January 2027** (section 5). Only U2.15 to U3.14 was checked with a multimeter. In the "Source" column: **P** = trace seen in the photos; **D** = part of the trace runs under a chip and was deduced.

![front of the board](fotos/frente_retificada.jpg)

## 1. Parts

| Ref. | Part | Function |
|---|---|---|
| U1 | 24C01A | TEST SETUP EEPROM |
| U2 | PEEL18CV8 "SERPAL" (read-protected) | decoding and I²C lines |
| U3 | SCC2691AC1N24 | UART |
| U4 | MAX232CPE | RS-232 levels |
| crystal | marked 368CS27 (should be 3.6864 MHz) | UART clock |
| C4-C7 | tantalum capacitors | MAX232 charge pump |
| D1, R4 | diode and resistor to V- | wired-OR TxD output |
| R1 | resistor to +5 V | SDA pull-up |
| LED1 / LED2 | green / red | receive / transmit |
| R5, D2 | not fitted | |

## 2. 50-pin connector

Odd pins are on the component side and even pins on the solder side. It matches the manual: all GND pins (5, 13, 27, 37, 43, 47, 50) reach the same trace.

| Pin | Signal | Goes to | Source |
|---|---|---|---|
| 3, 4 | +5V | supply | P |
| 5, 13, 27, 37, 43, 47, 50 | GND | ground | P |
| 8 | MA2 | U3.6 (A2) | P |
| 9 | MA3 | U2.2 | P |
| 10 | MA4 | U2.3 | P |
| 17 | MA10 | U2.5 | D |
| 20 | PA0 | U3.8 (A0) | D |
| 21 | PA1 | U3.7 (A1) | D |
| 22 | -RD | U2.8 and U3.1 (RDN) | D |
| 26 | REG4 | U2.6 | D |
| 29 to 36 | PD0 to PD7 | U3.22 to U3.15 (D0 to D7) | P/D |
| 39 | -WR | U3.23 (WRN) and U2.7 | P/D |
| 40 | -W | U2.4 | P |
| 46 | RESET | U3.11 | D |

The other pins are not used here, and neither is the interrupt (49).

## 3. PEEL pins

| Pin | Signal | Source |
|---|---|---|
| 1 | tied to pin 14 [probably the register clock] | D |
| 2, 3, 4, 5 | MA3, MA4, -W, MA10 | P/D |
| 6, 7, 8 | REG4, -WR, -RD | D |
| 9 | UART TxD (U3.3), which also goes to the MAX232 | P/D |
| 10, 20 | GND, +5V | P |
| 11 | RxD (MAX232 output 9), which also goes to U3.2 | P/D |
| 12 | EEPROM SCL | D |
| 13 | EEPROM SDA, which also goes to U3.5 (MPI) | D |
| 14 | goes to pin 1 | P/D |
| 15 | UART select (U3.14, CEN) | measured |
| 16, 17 | no trace found | D |
| 18 | LED2, red | D |
| 19 | LED1, green | D |

The deductions rest on two facts: traces on the component side cannot cross, and every signal has to get somewhere for the ROM to work.

## 4. How it works

SIMCHECK already decodes the 80h-9Fh block into a single signal, REG4. Inside that block the PEEL separates:

| Port | MA4 | MA3 | Destination |
|---|---|---|---|
| 80h, 181h ... 585h | 0 | 0 | UART |
| 1090h | 1 | 0 | EEPROM I²C lines |
| 1898h / 189Bh | 1 | 1 | another module ("handler"), not this one |

The address is repeated in the high byte because the MA lines are multiplexed: they carry A0-A7 first and then A8-A15. With both bytes equal, the signal does not change in mid-cycle.

At port 1090h the **data does not matter**: a write sets the line to 1 and a read sets it to 0. The line is chosen by -W and MA10, which the ROM prepares beforehand through ports 20h and 40h:

| -W | MA10 | Line |
|---|---|---|
| 0 | any | SCL |
| 1 | 0 | SDA |
| 1 | 1 | enables (1) or releases (0) SDA |

SDA is read through the UART's MPI input, bit 6 of port 585h.

**TxD output:** MAX232 output 7 goes through D1, and R4 pulls the line to V-. So the output only pushes up.

**What the EEPROM is for:** it keeps the TEST SETUP while the unit is off (size, speed, tests to skip, limits). At power-up the ROM copies it to RAM. Without the module SIMCHECK still works, but it returns to the factory setup every time it is switched on. The manual says the same (p. 80). On the Pico 2 board, the Pico's own flash does this job.

## 5. GAL16V8 in place of the PEEL

`gal/SERPAL_GAL16V8_v1.01.jed` goes into the same socket, in the same position. **It is not a copy of the PEEL**: these are new equations that satisfy the ROM. Any ordinary GAL16V8 (Lattice, Philips, National) of any speed will do.

| Simulated with ROM 2.54 and the 24C01A | Result |
|---|---|
| power-up | "SIMCHECK SETUP!", 22 bytes read, same as in the EEPROM |
| writing the setup with `{S` | 21 of 22 bytes match; the ROM itself clears the 9th (708h) at 068Bh |
| contention on SDA | none |
| UART selected by mistake at 1090h | never |
| control: MA10 inverted | "NVRAM WAS NOT DETECTED" |
| control: -W inverted | "NVRAM WAS NOT DETECTED" |

**On a real unit (1 January 2027):** U2.15 and U3.14 showed continuity and, with a GAL programmed with this JED, the module "worked 100%", in the owner's words. That confirms in practice the signals the JED uses. Still deductions: pin 1 tied to pin 14, and pins 16 and 17 with no trace, none of which the GAL needs.

### Trying it

1. Power off, U2 socket empty: check continuity between **U2 pin 15 and U3 pin 14**. If there is none, stop.
2. Insert the GAL with the notch towards the DB9 and switch on.
3. You should see "SIMCHECK SETUP!", the green LED on and the red one blinking now and then.

If "NVRAM WAS NOT DETECTED" appears, the UART is right and the mistake is in SCL, SDA, -W or MA10. If not even that message appears and the PC receives nothing, the mistake is in the UART select.

## 6. The two new boards

Our own design, with a 50-pin pass-through: one **male** connector on each side and the circuit in the middle. Both connectors are identical, pin for pin, so either one can go to SIMCHECK. Both boards share the same outline (100 x 92 mm), the same holes (M3) and the same LED positions, so they fit the same case.

![clone board](figuras/serial_clone_3d_v1.00.png)

![Pico 2 board](figuras/serial_pico2_3d_v1.00.png)

| | `placa_clone/` | `placa_pico2/` |
|---|---|---|
| Circuit | that of the original module, with a GAL16V8 | just a Pico 2, 1 diode, 2 LEDs and 2 resistors |
| PC connection | female DB9, straight cable | the Pico's USB (shows up as a COM port) |
| Logic tested on a real unit | yes (the GAL, in the original module) | **no**, simulation only |
| KiCad DRC | no errors, no missing connections; 17 silkscreen warnings | no errors, no missing connections; 21 warnings |
| Board manufactured | no | no |

Each folder has the schematic (and PDF), the board **routed** with Freerouting, the Gerbers in a zip file, and a `_sem_rotas` board with every part placed and no tracks, for hand routing.

**Why so many crossed tracks:** with right-angle connectors on opposite sides, one is rotated 180° relative to the other, so the 50 wires arrive in reverse order.

### Parts list: clone

| Ref. | Part |
|---|---|
| J1, J2 | 50-pin male shrouded IDC header, right angle |
| J3 | female DB9 for PCB, right angle |
| U1 | 24C01 or 24C02 |
| U2 | GAL16V8 with the `SERPAL_GAL16V8_v1.01` JED (or the original PEEL) |
| U3 | SCC2691AC1N24 (narrow DIP-24) |
| U4 | MAX232 |
| Y1, C8, C9 | 3.6864 MHz crystal and 2 x 22 pF |
| C1, C2, C3 | 100 nF |
| C4 to C7 | 10 uF x 25 V |
| D1 | 1N4148 |
| R1 / R4 | 10k / 4k7 |
| R2, R3 | 470 |
| LED1, LED2 | 3 mm, green (RX) and red (TX) |

### Parts list: Pico 2

| Ref. | Part |
|---|---|
| J1, J2 | 50-pin male shrouded IDC header, right angle |
| U1 | Raspberry Pi **Pico 2** (the original Pico does not accept 5 V) |
| D1 | 1N5817 (do not replace it with a wire) |
| R1, R2 | 330 |
| LED1, LED2 | 3 mm, green (RX) and red (TX) |

## 7. Pico 2 firmware

`firmware_pico2/simcheck_serial_v1.00.uf2`: hold BOOTSEL, plug in the USB cable and copy the file to the drive that appears.

One core only looks after the bus. The other handles USB, the LEDs and saving the setup to flash. With no saved setup, it starts with the factory one.

The binary was run on an emulated Cortex-M33 connected to ROM 2.54 on an emulated V20: the ROM found the module, and `{R` and `{S` worked. From -RD to valid data takes 16 to 24 instructions (about 0.1 to 0.2 us at 150 MHz, estimated). The original SCC2691 has an access time of the same order.

**What only the real unit can tell:** whether the Pico wakes up before SIMCHECK looks for the module, whether it answers in time on the real bus, and whether its 3.3 V outputs are enough.

### Wired trial, before ordering boards

| Pico 2 | Signal | Slot pin |
|---|---|---|
| GP0 to GP7 | PD0 to PD7 | 29 to 36 |
| GP8, GP9 | PA0, PA1 | 20, 21 |
| GP10, GP11, GP12 | MA2, MA3, MA4 | 8, 9, 10 |
| GP13 | MA10 | 17 |
| GP14 | -W | 40 |
| GP15 | REG4 | 26 |
| GP16 | -RD | 22 |
| GP17 | -WR | 39 |
| GP18 | RESET | 46 |
| GP19, GP20 | red LED, green LED (with 330 in series) | |
| GND | GND | 5 |
| VSYS, through the 1N5817 (band towards the Pico) | +5V | 3 |

Slot pins 1 and 2 carry **unregulated 9 V**. Keep away from them.

## 8. 3D printed case

![exploded view of the case](figuras/serial_caixa_explodida_v1.00.png)

`caixa_3d/`: base, lid and **one front panel per version**. It measures 106 x 99.6 x 31 mm and closes with **four M3 x 16 screws** from below. They go through the board holes and thread into the lid.

| File | When to use it |
|---|---|
| `base_v1.00.stl`, `tampa_v1.00.stl` (lid) | always (already in printing position, no supports) |
| `painel_clone_v1.00.stl` | clone board: DB9 and LEDs |
| `painel_pico_soldado_v1.00.stl` | Pico 2 soldered with its usual pin header |
| `painel_pico_soquete_v1.00.stl` | Pico 2 in an 8.5 mm socket |

**Assembly:** fit the panel over the DB9 (or the LEDs), lower board and panel together into the base, with the panel in its groove, put the lid on and fasten the screws.

Checked with KiCad's 3D models: no part touches the case, the board goes in freely, the lid goes down freely, and the 50-pin, DB9 and USB plugs reach their connectors. **It has not been printed yet.** Connectors from other makers may have different dimensions: compare first.

## 9. Files

`fotos/` (original photos, rectified ones and the closed module), `figuras/` (drawings), `gal/` (JED and source), `simulacao/` (simulators and results), `ferramentas/` (scripts that create the schematics and place the parts). `roda.py` and `roda_pico.py` need the emulator in `bank_adapter/simulacao` and your own ROM.
