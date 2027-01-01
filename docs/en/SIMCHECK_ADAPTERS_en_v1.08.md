# SIMCHECK: how the adapters work (v1.08, 1 January 2027)

*[Versão em português](../pt/ADAPTADORES_SIMCHECK_v1.08.md)*

Certainty of each item: **[ROM]** read in the ROM 2.54 code; **[PHOTO]** traces seen in photos; **[MEAS]** measured on the bench; **[MAN]** manual; **[INF]** my inference, still to be checked.

Socket holes: **E** = left column and **D** = right column (from the Portuguese *esquerda* and *direita*), numbered from top to bottom.

## 1. The secret of pin 31

The green connector is an ordinary 30-pin SIP with two extra pins:

| Pin | Name | Function |
|---|---|---|
| 31 | AUX1 | SIMCHECK **output** (bit 4 of port A0h) |
| 32 | VCC2 | copy of VCC with a lower current limit [MAN] |

Pin 31 does two jobs, and together they explain every adapter.

### 1.1 Identifying the adapter (resistor)

In standby the ROM drives pin 31 low, reads the data lines, drives it high again and reads once more (routine C9F9h) [ROM]. A 1k resistor between pin 31 and **one** data line makes only that line follow:

| Resistor from pin 31 to | Connector pin | The ROM understands | Message |
|---|---|---|---|
| DQ7 | 25 | x1 adapter | INSERT 1 CHIP |
| DQ6 | 23 | x4 adapter | INSERT 1 CHIP |
| DQ5 | 20 | ZIP adapter | INSERT 1 ZIP |
| DQ4 | 16 | **Bank Adapter** | PUT 1-9 CHIPS |
| none | - | ordinary module | INSERT MODULE |

So what changes is not the resistor value but **which data line it is connected to**. That is what the switch on the 1-bit / 4-bit DIP adapter (section 7) does: it takes the resistor to DQ7 or to DQ6.

### 1.2 Sending a command to the adapter (clock)

When the adapter has to change its configuration, the ROM (routine E9D1h) puts a 5-bit code on ordinary lines, as steady levels, and pulses pin 31. The **rising edge** tells the adapter to store the code [ROM].

| Code bit | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|
| Line | /CAS | /W | /RAS | A10 | A11 |
| Pin | 2 | 21 | 27 | 19 | 24 |

## 2. Bank Adapter

![Original Bank Adapter](../figuras/foto_bank_adapter_frente.jpg)

### 2.1 Why so many relays

Addresses and controls go to all sockets in parallel, with no switching. The relays are there so that **a single socket** can take both 16-pin and 18-pin chips, because four holes change function:

| Hole | At rest: 16 pins (64K/256K) | Energized: 18 pins (1M/4M) |
|---|---|---|
| E8 (left, 8th) | **VCC** | address |
| D2 (right, 2nd) | **/CAS** | **GND** |
| D4 (right, 4th) | address | **/CAS** |
| E5 (left, 5th) | address | A10, used only by the 4M [INF] |

Supply current does not go through ordinary logic switches, hence the relays. The 18-pin chip sits at the bottom (pin 1 in the 2nd hole) precisely so that almost everything else lines up: DIN, /W, /RAS and DOUT fall in the same holes.

E8 and D2 use two contacts each, K2 and K3 [INF: to share the current].

### 2.2 The circuit, part by part

![control section](../figuras/foto_bank_adapter_controle.jpg)

| Part | Function | Certainty |
|---|---|---|
| D1 and C2 | feed the control section (VX) from VCC | PHOTO |
| U1 74HC74 | stores two bits of the code: A11 (ACTIVE) and A10 (18 PINS) | PHOTO, ROM |
| R4 and C1 | reset U1 when VCC rises | PHOTO |
| T2 and K4 | ACTIVE: lights the LED, disconnects the ID resistor from DQ4 and connects DQ4 to BIT5 | PHOTO |
| T1 and K1-K3 | 18 PINS: swap the holes in the table above | PHOTO |
| R1 | ID resistor, 1k | PHOTO |

That is why **an LED that stays off during the test is an important clue**: K4 did not energize, or something is holding the LED down.

### 2.3 The test sequence [ROM]

1. Standby at 1.5 V: the ROM sees the resistor on DQ4 and shows "PUT 1-9 CHIPS".
2. F1: turns on 5 V and sends **code 1** (A11 only). K4 energizes and the LED lights. Sockets are in 16-pin mode.
3. On an error it sends **code 3** (A11 and A10). The other three relays energize and the test restarts in 18-pin mode (routine E9B1h).
4. Only if it fails again does it show the error.

So "NO MEMORY" and "CHECK -W, -RAS, -CAS" always come from the **second** attempt: with a bad 4164 they may appear just because the socket was already in 18-pin mode. Address line and stuck bit errors, on the other hand, show up directly, with no second attempt.

### 2.4 A real fault

On the board in the photos, a drop of solder joined the lower legs of R2 and R3. VCC reached the base of T1 through the LED resistor: T1 turned on by itself, the three relays went to 18 pins as soon as the 5 V came up, and the base held the LED at about 0.7 V. The simulation with that bridge reproduces the symptoms: LED always off and "ERROR: NO MEMORY". Removing the drop cured the fault.

### 2.5 The capacitors with jumpers

![back side with the capacitors](../figuras/foto_bank_adapter_verso.jpg)

The five assemblies on the back are filters for old, noise-sensitive chips [MAN]. The manual says to disconnect them for modern chips. Likely reason [INF]: the filtered hole is E8, which becomes an address with 1M/4M chips, and a capacitor there would ruin the signal.

## 3. The other adapters

| Adapter | How the ROM recognizes it | How it should work |
|---|---|---|
| x1 and x4 DIP (INN-8448-1 and -2) | resistor on DQ7 or DQ6 [ROM] | wiring only; one socket per pinout |
| PLCC/SOJ (-6) | same; the switches choose x1 or x4 [MAN] | the LEDs that light during the test suggest a circuit using pin 31 [INF] |
| ZIP (-7) | resistor on DQ5; decides x1 or x4 from the bits that respond (CB08h) [ROM] | four sockets, wiring only [INF] |
| 72-pin PS/2 (-3) | no resistor; found during the test (F0A5h) [ROM] | takes the code and connects **one byte at a time** to SIMCHECK's 8 bits |
| AST (-10) | no resistor; checked at F1A5h by the responses to codes 6, 4, 2, 1Fh and 1 [ROM] | like the PS/2, with a parity mode |
| x16, 40 pins (-12) | changes bit 0 of the code and checks whether bit PD3 follows (E724h) [ROM] | chooses between the two bytes |
| 30-pin PS/2, Mac IIfx, single /CAS | not detected: they look like an ordinary module | pin remapping, wiring only |
| 40-BIT PORT, DIMM, DRAM CARD | through the 50-pin connector, 8255 at 888h-88Bh [ROM] | own 8255 for width and voltage |

### 3.1 PS/2 adapter codes [ROM; byte names INF]

| Bits | Meaning |
|---|---|
| 3 and 2 | which of the 4 bytes (0 to 3) |
| 1 | which of the 2 banks |
| 0 | disconnects all bytes |
| 4 | instead of the memory, read the module's presence-detect pins PD1-PD4, on DQ1-DQ4 |

### 3.2 Repair steps for any adapter

1. **Wrong message in standby:** ID resistor or pin 31. Use test 4 of the test ROM.
2. **Right message but the test fails:** the code is not being stored. Check VCC at the adapter's chip and the pin 31 pulse at its clock input.
3. **Only one bit fails:** that bit's data line, or the relay it goes through.
4. **All fail with an address error:** use test 3 (probe) to follow the line.

## 4. Test ROM

It is ROM 2.54 with the **DEMO (F3 key) replaced by 6 tests**. The rest of the code is unchanged. Standby shows "F3=TESTE 32 PINO" (F3 = 32-pin test).

The repository has only the code of the tests; the full ROM is made from a dump of **your own** 2.54 EPROM (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`). There are two ways.

**With the patch (easier):** apply `rom_teste/simcheck254_teste_v1.01.ips` to a copy of the dump with any IPS patching program, such as Lunar IPS or Floating IPS. The IPS format does not check the input file: compare the md5 before and after.

**Building from source**, with Python 3 and GNU binutils for x86:

```
bash rom_teste/fonte/compila.sh your_rom.bin simcheck254_test.bin
```

Either way the result should have md5 `1cd28d0587974648f3c4bd74babb2685`.

**It has been tested only in emulation, not yet on a real unit.** Keep the original EPROM.

In the menu: F1 enters, F2 goes to the next one, ESC goes back. In all tests except number 4, the 5 V supply stays on.

| Test | What it does | Keys |
|---|---|---|
| 1 OUTPUTS | drives **one pin at a time**, 1 to 32; the others stay still | F1/F2 change the pin; F3: blinking, fixed at 0, fixed at 1 |
| 2 DQ INPUTS | live view of DQ0-7 and parity, and the pin that is low | F1 changes the pin 31 level |
| 3 PROBE | tells you the **name of the signal** you are touching | start with the probe free and press F1 |
| 4 IDENTIFY | shows which DQ has the resistor | - |
| 5 RELAYS | sends codes 0, 1 and 3 and checks that K4 released the resistor | F1 goes to the next code |
| 6 RAM | tests the 9 sockets nonstop, shows good and bad chips and the address line | F3 swaps 16/18 pins |

**Test 3:** connect a wire with a **1k resistor** to pin 3 (DQ0) of the connector and use the other end to touch points on the board. The LCD shows, for example, "P11 A4". It recognizes A0-A11, /CAS, /RAS, /W and AUX1, and also GND. With VCC or a free probe it shows "SOLTA / VCC".

**Test 6:** `+` good, `F` bad, `-` no response. Line 2 shows "BOM VOLTA 0012", "LINHA A4 (P11)", "ERRO DE DADOS" or "NENHUM RESPONDE". On 18-pin chips it tests only the first 64K; "256K" there just means that A8 works.

### 4.1 Messages on the LCD (in Portuguese)

| LCD | Meaning |
|---|---|
| F1=ENTRA F2=PROX | F1 = enter, F2 = next |
| 1 SAIDAS / 2 ENTRADAS DQ / 3 PONTA DE PROVA | 1 outputs / 2 DQ inputs / 3 probe |
| 4 IDENTIFICA / 5 RELES BANK AD. / 6 RAM NO BANK AD | 4 identify / 5 Bank Adapter relays / 6 RAM in the Bank Adapter |
| PINO | pin |
| PISCANDO 0 / 1 | blinking 0 / 1 |
| FIXO EM 0, FIXO EM 1 | fixed at 0, fixed at 1 |
| MEDIR: 5,0 V | measure: 5.0 V |
| ENTRADA: TESTE 2 | input: use test 2 |
| TODAS EM 1 | all high |
| EM 0:P | low: pin |
| SOLTE A PONTA E APERTE F1 | free the probe and press F1 |
| PONTA 1K NO P3 | 1k probe on pin 3 |
| GND / FIXO EM 0 | GND or fixed at 0 |
| SOLTA / VCC | free, or on VCC |
| ADAPTADOR: x1 (R EM DQ7) | adapter: x1 (resistor on DQ7) |
| SEM RESISTOR ID | no ID resistor |
| COD0 LED APAGADO | code 0, LED off |
| COD1 LED+16 PIN, COD3 LED+18 PIN | code 1, LED on, 16-pin mode; code 3, 18-pin mode |
| ID LIGADO, ID SOLTO | ID resistor connected, released |
| FALHA | fail |
| TESTANDO... F3=16/18 PINOS | testing... F3 = 16/18 pins |
| BOM VOLTA 0012 | good, pass 0012 |
| LINHA A4 (P11) | address line A4 (pin 11) |
| ERRO DE DADOS | data error |
| NENHUM RESPONDE | no chip responds |

### 4.2 Building an LED board

| Signals | Level | How to show them |
|---|---|---|
| /CAS, /RAS, /W, A10, A11, AUX1 | truly steady | plain LED with a resistor |
| A0-A9 | short pulses, valid only at the falling edge of /RAS and /CAS | oscilloscope triggered by /RAS, or a latch (74HC574) before the LEDs |
| DQ0-DQ7 and DP | pulses during the write, with the chosen pin low | oscilloscope triggered by /W |
| /CASP (28) | [INF] | check with an oscilloscope |

## 5. New Bank Adapter

Folder `bank_adapter/novo`. Same logic and same outline as the original.

![3D view of the board](../figuras/placa_bank_adapter_3d_v1.03.png)

![board drawing](../figuras/placa_bank_adapter_v1.03.png)

Bottom side, with the texts in copper:

![bottom of the board](../figuras/placa_bank_adapter_verso_v1.03.png)

| Qty | Part |
|---|---|
| 9 | 20-pin ZIF socket (footprint of the 3M/Textool 220-3342, as in the original) |
| 4 | 5 V, 8-pin DPDT relay (HK19F-DC5V, G5V-2) and DIP-16 socket |
| 1 | 74HC74 and DIP-14 socket |
| 2 | BC337 |
| 1 / 2 | 1N5817 / 1N4148 |
| 3 / 1 / 1 | 1k / 330 / 10k |
| 10 / 1 | 100 nF / 10 uF |
| 1 / 1 | 5 mm amber LED / 32-pin header |

- **Relay:** in the HK19F datasheet, the 5 V coils range from 56 to 167 ohms and pull in at up to 3.75 V. Prefer 125 ohms (0.20 W) or 167 ohms (0.15 W). The 56 and 70 ohm ones draw too much current.
- **Numbers:** with 125 ohms and a Schottky D1, about 4.5 V reach the coil. All four relays energized draw about 145 mA from the test VCC. The original draws about 90 to 110 mA. I do not know SIMCHECK's limit: with 167 ohms it matches the original.
- **Check the relay pinout with an ohmmeter** before soldering: coil 1-16; 4-6 and 13-11 closed at rest.
- **ZIF holes:** 1.0 mm, the same as the pin header. ZIF socket pins are thicker than IC pins.
- **Dimensions:** the outline came from the photos, using the connector as a ruler (about 2 mm of error). Print it at 1:1 and lay it over the original before ordering boards.
- J1 is a straight header pointing down, as in the original.
- **Routed since v1.02** with an autorouter (Freerouting): 0.3 mm signal tracks, 0.9/0.45 mm vias and a GND pour on both sides. DRC shows no errors and no missing connections, only one silkscreen warning at the board edge.
- **It has not been manufactured or built yet.**

### 5.1 Simulation results

The original ROM was run against the **netlist exported from KiCad**, with relays, transistors and latch interpreted from it. It is a logic simulation: it does not cover noise or relay timing.

| Board | Chips | Result |
|---|---|---|
| new | 1 and 9 x 4164 | BASIC TEST OK, 64Kx1 and 64Kx9 |
| new | 1 x 41256 | BASIC TEST OK, 256Kx1 |
| new | 5 x 1Mx1 | BASIC TEST OK, 1Mx5 (tried 16 pins and moved to 18 by itself) |
| new | 1 x 4Mx1 | BASIC TEST OK, 4Mx1 |
| new | none | ERROR: NO MEMORY (correct) |
| original | 1 x 4164 | BASIC TEST OK, 64Kx1 |
| original with the solder drop | 1 x 4164 | ERROR: NO MEMORY, LED always off |

## 6. Still to be checked on the original board

- **K1-K3 contacts:** the swaps at E8, D2 and D4 follow from the chip pinouts; the one at E5 is an inference. Which relay pin carries each one is still unknown. In the photos K1.7, K2.2 and K3.2 are on the same trace, which does not match my drawing.
- Addresses that were not measured: E5, E6, E7, E9, D7, D9, D10.
- Values of R3 (330 or 390) and R4 (looks like 10k).

## 7. 1-bit / 4-bit DIP adapter

Folder `adaptador_1e4bits`. It tests one chip at a time and is wiring only: four sockets, one resistor and one switch. The design dates from 2018, was made in Eagle, and was converted to KiCad with the same positions. In v1.03 the board was rerouted with an autorouter (Freerouting), with a GND pour on both sides. The 2018 routing, with XU2 already fixed, is v1.02, in `arquivo`.

![1-bit / 4-bit adapter](../figuras/placa_1e4bits_3d_v1.03.png)

Bottom side, with the texts in copper:

![bottom of the adapter](../figuras/placa_1e4bits_verso_v1.03.png)

| Socket | Chip | Switch |
|---|---|---|
| XU1 | 16-pin x1: 4164, 41256 | 1 Bit |
| XU2 | 18-pin x1: 1Mx1 | 1 Bit |
| XU3 | 18-pin x4: 4464 | 4 Bit |
| XU4 | 20-pin x4: 44256, 1Mx4 | 4 Bit |

- **Data line names:** this schematic uses DQ1 to DQ8, and the rest of the guide uses DQ0 to DQ7. DQ8 here is DQ7 there.
- **XU2 fixed in v1.02:** the 2018 design had pin 16 on GND and /CAS on pin 4, which cannot work with a 1Mx1. Now **/CAS is on pin 16 and pin 4 is left open**. If you built the 2018 board, make the same change with a trace cut and a wire. v1.01 is in `arquivo`.
- **Change from the Eagle version:** the socket holes went from 0.81 to 1.016 mm, the same as the pin header, so that ZIF sockets fit.
- **Checks:** apart from the XU2 fix, the nets match the Eagle design. Schematic and board agree on all 109 pins, and DRC shows no errors and no missing connections, only silkscreen and library warnings. v1.03 has not been manufactured yet.

## 8. 40-BIT PORT: 90-pin connector (J3)

The 40-BIT PORT (INN-8484) is the accessory that turns a SIMCHECK into a SIMCHECK PLUS and tests 72-pin SIMMs. Connector J3 has two rows: odd pins on one side, even pins on the other.

| Pin | Signal | Pin | Signal | | Pin | Signal | Pin | Signal |
|---|---|---|---|---|---|---|---|---|
| 1 | `+5` | 2 | `WE_1` | | 47 | `DQ19` | 48 | `DQ20` |
| 3 | `X36/-X40` | 4 | `WE_3` | | 49 | `GND` | 50 | `-CAS0` |
| 5 | `NC1` | 6 | `NC2` | | 51 | `A10_CAS2` | 52 | `A11_CAS3` |
| 7 | `GND` | 8 | `DQ0` | | 53 | `-CAS1` | 54 | `-RAS0` |
| 9 | `DQ1` | 10 | `DQ2` | | 55 | `-RAS1` | 56 | `DQ21` |
| 11 | `DQ3` | 12 | `DQ4` | | 57 | `-WA` | 58 | `VSS/NC` |
| 13 | `DQ5` | 14 | `DQ6` | | 59 | `DQ22` | 60 | `DQ23` |
| 15 | `DQ7` | 16 | `VDD` | | 61 | `DQ24` | 62 | `DQ25` |
| 17 | `-CASP` | 18 | `A0` | | 63 | `DQ26` | 64 | `DQ27` |
| 19 | `A1` | 20 | `A2` | | 65 | `DQ28` | 66 | `DQ29` |
| 21 | `A3` | 22 | `A4` | | 67 | `DQ30` | 68 | `DQ31` |
| 23 | `A5` | 24 | `A6` | | 69 | `VDD` | 70 | `DQ32` |
| 25 | `OE_A10` | 26 | `DQ8` | | 71 | `DQ33` | 72 | `DQ34` |
| 27 | `DQ9` | 28 | `DQ10` | | 73 | `DQ35` | 74 | `DQ36` |
| 29 | `DQ11` | 30 | `DQ12` | | 75 | `DQ37` | 76 | `DQ38` |
| 31 | `DQ13` | 32 | `DQ14` | | 77 | `PRD1` | 78 | `PRD2` |
| 33 | `DQ15` | 34 | `A7` | | 79 | `PRD3` | 80 | `PRD4` |
| 35 | `DQ16` | 36 | `VDD` | | 81 | `DQ39` | 82 | `GND` |
| 37 | `A8` | 38 | `A9` | | 83 | `AUX1` | 84 | `A10` |
| 39 | `-RAS3` | 40 | `-RAS2` | | 85 | `AUX2` | 86 | `A11` |
| 41 | `DQ17` | 42 | `DQ18` | | 87 | `WE_4` | 88 | `WE_5` |
| 43 | `GND` | 44 | `VDD` | | 89 | `WE_2` | 90 | `+5` |
| 45 | `GND` | 46 | `VDD` | |  |  |  |  |

- **Names:** a leading `-` means active low. There are 40 data bits (DQ0 to DQ39), 12 address lines, four -RAS, four -CAS and -CASP.
- **Dual-function pins:** 51 (`A10` or `-CAS2`), 52 (`A11` or `-CAS3`), 25 (`-OE` or `A10`) and 3 (x36 or x40 module). [INF, from the name]
- **PRD1 to PRD4:** the presence-detect pins of the 72-pin SIMM.
- **Source:** pinout given by INNOVENTIONS to the author. Check it with a multimeter before connecting anything.

## 9. SRAM tester: ports and pinout [ROM]

A module on the 50-pin connector, with a 32-pin ZIF socket. Used on a real unit on 1 January 2027 with a 62256 and a 128K x 8 SRAM.

**The test writes to the whole chip.** Do not insert an NVRAM, EEPROM, FRAM or battery-backed SRAM whose contents matter to you.

The chip sits directly in the V20 memory map, in a 32 KB window at segment 4000h. The lines reach the socket out of order, and the missing ones come from an 8255 at 888h-88Bh, which also handles voltage and pin routing.

| Port | Bits | Function |
|---|---|---|
| 888h (A) | 0-4 | enable the data path, active low: 1Eh = x8, 19h = x4 with /OE, 15h = x4, 0Dh = x1, 1Fh = off |
| | 5 | used to detect the chip |
| | 6-7 | pin routing: 80h = 28 and 32 pins, C0h = 24 pins, 00h or 40h = x4 and x1 |
| 889h (B) | 0-3 | voltage code (0 to 9: 6.5 / 5.5 / 5.0 / 4.5 / 3.7 / 3.5 / 3.3 / 3.1 / 2.2 / 2.0 V) |
| | 4 | turns off the chip supply |
| | 5-7 | access time |
| 88Ah (C) | 0, 1, 2, 5, 3, 4 | socket pins 26, 27, 28, 29, 30 and 32: address or supply [INF]. 10h = 32 pins, 18h = 28, 14h = 24, 12h = 22, 11h = 20 |
| | 6-7 | 80h = /OE held high; C0h = measures access time |
| 88Bh | | 8255 control |

32-pin socket pins for x8 chips (smaller ones sit at the bottom, with pin 16 on GND):

| On the chip | A0 | A1 | A2 | A3 | A4 | A5 | A6 | A7 | A8 | A9 | A10 | A11 | A12 | A13 | A14 | A15 | A16 | A17 | A18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pin | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 27 | 26 | 23 | 25 | 4 | 28 | 3 | 31 | 2 | 30 | 1 |
| Comes from | A0 | A1 | A2 | A3 | A4 | A5 | A10 | A11 | C1 | C0 | A6 | A8 | A7 | C2 | A9 | A13 | A12 | C3 | A14 |

"Comes from": A = V20 address line; C = bit of port 88Ah.

Data D0-D2 on 13-15 and D3-D7 on 17-21; /CE on 22, /OE on 24, /WE on 29 and GND on 16.

**Results on a real unit:**

| Chip | Access time | Lowest voltage | Retention at 2.0 V |
|---|---|---|---|
| 62256 | 65 ns | 3.1 V, at 115 ns | no |
| 128K x 8 | 61 ns | 3.1 V, at 81 ns | yes |

## 10. Serial module

The serial module (INN-8448-11) has its own folder: [modulo_serial](../../modulo_serial). It holds the circuit, the GAL that replaces the protected PEEL, two new boards (one like the original and one with a Pico 2) and the 3D printed case.
