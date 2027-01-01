# SIMCHECK 2.54 - Functions and peripherals manual (v1.07)

*[Versão em português](../pt/SIMCHECK254_manual_v1.07.md)*

Analysis of a SIMCHECK EPROM with firmware 2.54 (65,536 bytes, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`), cross-checked against the original SIMCHECK/SIMCHECK PLUS manual.

**Certainty marks:** **[ROM]** = read in the code; **[MAN]** = stated in the manufacturer's manual; **[UNIT]** = seen on a real unit; **[INF]** = my own inference, not yet confirmed on the board. The code was read and partly run in emulation.

The EPROM is not in this repository: the firmware belongs to INNOVENTIONS.

## 1. Identification

| Item | Value |
|---|---|
| Unit | SIMCHECK / SIMCHECK PLUS (INNOVENTIONS, Houston TX). Not the SIMCHECK II |
| Firmware | version 2.54, written by David Y. Feinstein, 17 Sep 1997 09:24:45 [ROM] |
| CPU | NEC V20 at 10 MHz, 0/1 wait state [MAN] |
| EPROM | 64 KB (27C512), socket U8 [MAN] |
| RAM | 2 KB or 8 KB, detected by the firmware [ROM] |
| Display | 16x2 LCD, HD44780 compatible |
| PAL | U9 = SIMPAL12; lower board revision C or newer [ROM][MAN] |

Byte 0000h of the EPROM is 88h. At boot the routine `Verifica_PAL_U9` (FD8Dh) reads that byte through CS; if it is not 88h, the unit loops on a message saying the PAL or the lower board is wrong. [ROM]

The V20 runs the 8086/80186 instruction set and adds its own instructions (0Fh prefix). No NEC-only instruction showed up in the traced code, so the listing can be read as 80186. [ROM]

## 2. Hardware overview

| Block | Component | Purpose |
|---|---|---|
| Processor | V20 | runs the whole test |
| Timer | 82C54 | time base and beeps |
| Parallel interface | 8255 no. 1 | LCD, keys, speaker, voltage |
| Expansion interface | 8255 no. 2 | 40-bit port and adapters |
| Serial | SCC2691 (serial interface module) | communication with a PC |
| Setup memory | I²C EEPROM | stores the TEST SETUP |
| DRAM timing | latches + PAL + delay lines | generates -RAS, -CAS, -CAS9, -W |
| Programmable supply | 2 regulators, 1.5 to 6.5 V [MAN] | powers the module under test |

The manual also gives: 9 VDC 1 A adapter, address multiplexer delay in 2.5 ns steps, ±5 ns delay synthesis, and access time from 150 down to 20 ns in 5 ns steps. [MAN]

## 3. Memory map [ROM]

| Address (segment:offset) | Contents |
|---|---|
| 0000:0000-03FF | interrupt table (256 vectors, all pointing to F000:AB6C) |
| 0000:0400-04FF | stack (SS=0040h, SP=0100h) |
| 0000:0500-08FF | variables |
| 0000:0700-0719 | RAM copy of the EEPROM setup |
| 4000:xxxx and 8000:xxxx | windows into the DRAM under test |
| 4200, 4500, 5000, 6000, 7000, B000 | other segments used by specific tests (purpose not analyzed) |
| F000:0000-FFFF | EPROM; reset at FFF0 jumps to F000:8000 |

The routine `DUT_Copia256K` (BBAAh) copies 256 KB between the 4000h and 8000h windows, in the direction chosen by AL.

## 4. I/O ports [ROM]

| Port | Device | Use |
|---|---|---|
| 00h | 82C54 counter 0 | divides by 100 |
| 01h | 82C54 counter 1 | divides by 10000: periodic interrupt |
| 02h | 82C54 counter 2 | speaker tone |
| 03h | 82C54 control | 36h (c0), 70h (c1), B6h (c2) |
| 20h | control latch 1 | DRAM test lines |
| 40h | control latch 2 | DUT supply, cycle type |
| 60h | timing latch | speed table code |
| A0h | 8255 A | voltage code and supply bits |
| A1h | 8255 B | LCD data bus |
| A2h | 8255 C | keys (bits 4-7) and LCD control (bits 0-2) |
| A3h | 8255 control | mode 88h; sets/clears single bits of C |
| 080h, 181h, 282h, 383h, 484h, 585h | SCC2691 | the high byte is the register number |
| 888h, 889h, 88Ah, 88Bh | 8255 no. 2 | A, B, C and control |
| 1090h | I²C lines (serial module) | EEPROM |
| 189Bh / 1898h | I²C lines ("handler" mode) | initialized with E0h at boot |

The latches are write-only, so the firmware keeps a **shadow copy** in RAM: 501h (port 20h), 502h (40h), 503h (60h), 504h (A0h).

### 4.1 8255 port C (A2h/A3h)

| Bit | Signal | Note |
|---|---|---|
| PC0 | LCD R/W | |
| PC1 | LCD RS | 0 = command, 1 = data |
| PC2 | LCD E | enable pulse |
| PC3 | speaker gate | writing 7 to A3h turns it on, 6 turns it off |
| PC4 | F1 key | active low |
| PC5 | F2 key | active low |
| PC6 | F3 key | active low |
| PC7 | ESC key | active low |

### 4.2 Port 20h latch

Read in the code (routines C0A5h-C430h and the diagnostic screens) and consistent with the ROM emulation.

| Bits | Function |
|---|---|
| 1 and 0 | /RAS: `11` normal; `10` forced to 0; `00` forced to 1; `01` normal, with A9 following the window |
| 2 | 0 = normal /CAS; 1 = /CAS held at the level given by bit 0 of port 40h |
| 3 | selects the other half of A9 (PA18*); the "Clk:1 / Clk:2" screen also uses this bit |
| 4 | 0 = normal /W; 1 = /W held at the level given by bit 1 of port 40h |
| 5 | set at the slowest speeds (index 0Bh and up) |
| 6 | 0 = parity path (/CASP), which arrives on D0; 1 = bits 1 to 8 |
| 7 | C320h, C335h and C34Ah clear, set and toggle it; function unknown |

### 4.3 Port 40h latch

| Bits | Function |
|---|---|
| 0 | forced /CAS level: 1 = pin low |
| 1 | forced /W level: 1 = pin high |
| 2 and 3 | set in `DUT_Liga_40h`, cleared in standby [INF: expansion supply] |
| 4 and 5 | A10, in the two address phases |
| 6 and 7 | A11, in the two address phases |

**Port A0h:** bits 0-2 = voltage; bit 3 = 1 turns Vdd off (it drops to 1.5 V); bit 4 = **AUX1, pin 31**.

**Addresses at the connector:** A0-A7 come from address bits n and n+8; A8 from PA16 and PA17; A9 from the window (4000h or 8000h) and from bit 3 of port 20h.

The protocol used with the adapters is in the [adapter guide](../en).

### 4.4 Timer and time keeping

Counter 0 divides by 100 and counter 1 by 10000. The clock routine adds **0.2 s** at each interrupt [ROM], so the interrupt period is 200 ms, which points to a 5 MHz clock on the 82C54 [INF].

Sounds: `Som_Erro` (divisors 96h and FFh), `Som_Bip` (1Eh), `Som_BipAgudo` (14h).

## 5. LCD and custom characters

Initialization: command 38h four times, 0Ch, 06h. Clear = 01h. Position = 80h + address (the second line starts at C0h). [ROM]

The firmware loads 8 custom characters into CGRAM (`LCD_CarregaCGRAM`, 64 bytes). There are two sets; the drawings below were generated from the ROM bytes.

**Set A (C025h)** - progress bar, arrow and check mark:

![set A](../figuras/cgram_A_v1.01.png)

**Set B (C065h)** - spinning "clock/timer", arrows and check mark:

![set B](../figuras/cgram_B_v1.01.png)

The manual calls the test animation the "graphic display". The labels under each drawing are mine, in Portuguese.

## 6. Scrambled texts

Most messages are encrypted in the EPROM, which is why they do not show up in a hex editor. The routine `LCD_Imprime` (BDE9h) works like this [ROM]:

1. If the first byte is **DFh**, the text is encrypted, with a starting key of 62h. Otherwise it is plain text.
2. For each byte: `character = byte - key`; then `key = key - 2`.
3. The text ends at 00h or 7Dh (`}`).
4. 5Eh (`^`) followed by a digit N inserts N spaces.
5. After 16 characters it moves to line 2; the maximum is 32.

In Python the core is: `c = (b - k) & 0xFF; k = (k - 2) & 0xFF`. The appendix lists the error and warning messages; `desmontagem/textos.py` decodes all of them from your own EPROM dump.

## 7. Keyboard and state machine

The single interrupt (`ISR_Unica`, AB6Ch) runs every 200 ms. It reloads the timer, increments counters, updates the clock, reads keys and serial, and calls the routine pointed to by variable **532h**. [ROM] Each screen stores its own handler there, and that is how F1/F2/F3 change function.

| Code in AL | Key | Value read at A2h (high nibble) |
|---|---|---|
| 1 | F1 | E0h |
| 2 | F2 | D0h |
| 3 | F3 | B0h |
| 4 | ESC | 70h |

Handlers usually do `mov sp,100h; sti; jmp`: they drop whatever was running and restart in the new state.

### 7.1 Test phase (variable 60Eh, also sent to the PC)

| Value | Phase |
|---|---|
| 00h | standby |
| 10h | BASIC |
| 20h | EXTENSIVE |
| 21h to 28h | sub-phases: cycling, page, voltage bounce, march, relative refresh, relative spikes, chip-heat, F.T. |
| 30h | SINGLE BIT |
| 40h | AUTO-LOOP |
| 60h | demonstration |
| 80h | F2 menu |
| FFh | diagnostics |

The match between 21h-28h and the names comes from the order of the "skip" flags that the code checks before each one. [INF]

## 8. Unit functions (menu tree)

### 8.1 Boot [ROM]

1. Programs the 8255s and clears the latches.
2. Tests the RAM with AA55h and finds out whether there are 2 KB or 8 KB ("Selftest: OK 2K/8K" or "BAD RAM code 100").
3. Initializes the LCD, the 82C54 and the vectors; checks the PAL.
4. Detects the serial port, loads the CGRAM, looks for the SRAM tester and adapters.
5. Loads the setup from the EEPROM and enters standby.

### 8.2 Standby

The default message is "INSERT MODULE" / "F1=BASIC TEST". Depending on the adapter detected it changes to TEST DRAM CARD, TEST 72-P DIMM, TEST 168P DIMM, TEST 144P DIMM, INSERT PS2 SIMM, INSERT AST SIMM, INSERT X16 SIMM, INSERT 1 ZIP, INSERT 1 CHIP, PUT 1-9 CHIPS, POWER BOOK TEST, PUT SRAM MODULE or USE 40-BIT PORT. [ROM]

| Key | Action |
|---|---|
| F1 | BASIC test (8320h) |
| F2 | setup menu (B68Ah) |
| F3 | demonstration (E425h) |
| ESC | back to standby (from any screen) |

### 8.3 F2 menu

"F1=TEST SETUP F2=DIAGNOSTIC / F3=TEST FLOW".

**TEST SETUP (F1)** - forces size, type and speed:

| Screen | Options |
|---|---|
| 1 | F1 = AUTO, F2 = S.SIMM/40-BIT, F3 = MORE |
| 2 | F1 = AST, F2 = STATIC RAM, F3 = MORE |
| 3 | F1 = EDO (on/off), F2 = LIMITS, F3 = PS2 |
| LIMITS | F1 = SOFT ERRORS, F2 = R.REF, F3 = R.SP |
| S.SIMM/40-BIT | F1 = STANDARD SIMM, F2 = 40-BIT PORT |

A forced value is shown with the prefix `@`; a speed limit with `^`. AUTO (or a power cycle) returns to automatic. [MAN]

**TEST FLOW (F3)**: F1 = SET BASIC (NORMAL or SHORT/PARTIAL), F2 = SET EXTENSIVE (enables or disables each step: BASIC, V.C., PAGE, V.B., MARCH, R.R., R.S., C.H., F.T., LONG), F3 = CUSTOMIZATION. At the end: F1 = REVIEW, F2 = SAVE (writes the EEPROM), F3 = RESET.

### 8.4 Diagnostics (secret code)

In standby: **F2, F2** ("ENTER CODE FOR DIAGNOSTIC MODE" appears) and then **F2, F1, F3**. Confirmed in the code (B6D5h, B6F8h, B722h) and in the manual (section 4.5 and appendix G).

| Key | Function |
|---|---|
| F1 | VOL/SPD CYCLE: steps through the 8 voltages and 15 speed indexes, good for an oscilloscope |
| F2 | DATA PATH: memory window tests (PA18/PA19), forcing of -CAS, -RAS, -CAS9, -W, Clk:1/2, CAS RD/CAS WR/NO CAS |
| F3 | SUPERVISOR: F1 = ON, F2 = OFF |

### 8.5 Supervisor mode

- Shows the failing pattern in hexadecimal. [MAN]
- Adds the speed table in use after the speed: space = table 0, `.` = table 1, `:` = table 2. [MAN][ROM]
- On 1M modules, marks each chip as P (fast page) or N (nibble). [MAN]
- After an error, F2 allows "CONTINUE (ERROR)". [MAN][ROM]
- F3 on this screen toggles variable 683h; I did not find out its effect.

## 9. Test modes

| Mode | How to enter | What it does |
|---|---|---|
| BASIC | F1 in standby | finds size, type, speed, wiring errors, addressing errors and bad bits |
| EXTENSIVE | automatic 5 s after BASIC, or F1 | voltage cycling, page mode, voltage bounce, march, relative refresh and spikes, chip-heat |
| AUTO-LOOP | after EXTENSIVE | endless varied patterns, for pattern-sensitive faults |
| SINGLE BIT | F3 after BASIC | tests chip by chip and reports the speed of each one |
| DEMO | F3 in standby | presentation |

Keys during the tests: F1 skips the wait or the step; F2 during BASIC opens "SPEED OVERRIDE F2=UP F3=DOWN"; ESC aborts. Bad bits are marked with `F`. [MAN][ROM]

Algorithms [MAN, appendix D]: MARCH, CHECKER, WALKING 0, WALKING 1 and "surround disturb", with different patterns on each pass. The test loops (voltage cycling, page mode, bounce, march, refresh, spikes, chip-heat, F.T. and auto-loop) are explained in [How SIMCHECK tests memory](SIMCHECK_how_the_tests_work_v1.01.md).

"Relative Refresh" and "Relative Spikes" results are **comparative**, taken outside specification: a higher number is better, and they do not raise errors. [MAN]

## 10. Voltage and speed [ROM]

Voltage code (low bits of port A0h):

| Code | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Normal (V) | 6.5 | 5.5 | 5.0 | 4.5 | 4.5 | 4.0 | 3.8 | 3.6 |
| 40-bit port (V) | 6.5 | 5.5 | 5.0 | 4.5 | 3.5 | 3.3 | 3.2 | 3.0 |
| SRAM tester (V) | 6.5 | 5.5 | 5.0 | 4.5 | 3.7 | 3.5 | 3.3 | 3.1 |

The SRAM tester also has codes 8 (2.2 V) and 9 (2.0 V, used by the retention test). The tables are at C7B9h, C7E1h and 6B87h.

These are the labels the firmware shows; they are worth checking with a multimeter. There is also the choice "SELECT TEST VOLT F1=5V F2=3.3V".

Speed: the index selects a byte in one of three tables, which is sent to port 60h (`Define_Velocidade`, C8DDh).

| Table | Address | 16 values (hex) |
|---|---|---|
| 0 | C950h | 00 00 09 11 19 4C 54 5C 64 6C 9C A5 AD DD E5 ED |
| 1 | C960h | 00 00 08 12 42 4A 52 5A 62 95 9D A4 AD DD E5 ED |
| 2 | C970h | 00 00 09 11 19 4C 54 5C 8C 94 9C A5 AD DD E5 ED |
| DIMM | 6B2Fh | 00 01 09 11 19 21 29 59 61 69 99 A1 A9 D9 E1 E9 |

The speed texts are at C50Eh (0 to 150 ns in steps of 10) and C556h (0, 5, 15 ... 145). The exact index-to-nanosecond relation has not been mapped yet. The manual says access time is measured at 4.5 V.

## 11. Setup EEPROM [ROM]

I²C protocol done in software (bit-banged); address A0h for writing and A1h for reading.

| Address | Contents |
|---|---|
| 0 | signature BFh (without it: "NVRAM WAS NOT DETECTED" / "SETUP FAILED") |
| 1 to 26 | copied to RAM 700h-719h |
| RAM 700h | forced size (61h = automatic) |
| RAM 701h | number of bits |
| RAM 702h | speed (61h = automatic) |
| RAM 703h, 704h, 707h, 709h | module type options |
| RAM 705h, 706h | selected Presence Detect table |
| RAM 708h | 1 = the speed in 702h is only a limit |
| RAM 70Ah | 1 = short BASIC (partial test) |
| RAM 70Bh-713h | skip flags: BASIC, V.C., PAGE, V.B., MARCH, R.R., R.S., C.H., F.T. |
| RAM 714h | 1 = use the 40-BIT PORT |
| RAM 715h | no use found |
| RAM 716h | 1 = EDO test enabled |
| RAM 717h-719h | limits for soft errors, Relative Refresh and Relative Spikes (0 = no limit) |

Read from a unit with the factory setup: `61 01 61 00 00 00 10`, and zeros from there on (700h to 714h). [UNIT]

## 12. Serial link to the PC

The manual says the protocol is proprietary and does not publish it; what follows came from the code and was checked on 1 January 2027 by talking to a real unit (**[UNIT]**). DB9 connector: pin 2 TxD, pin 3 RxD, pin 5 GND [MAN]. The link runs at **9600 bps, 8N1**. [ROM][UNIT]

The [SIMCHECK Link](../../programa_pc) program uses this protocol.

### 12.1 PC to SIMCHECK

| Byte | Effect |
|---|---|
| `0` | ESC |
| `1` | F1 |
| `2` | F2 |
| `3` | F3 |
| `{L` | answers `*` and the current phase (60Eh) |
| `{S` | standby only: answers `*`, receives 22 bytes (into 700h to 715h), returns each byte **plus 1**, writes the EEPROM and answers `*` at the end [UNIT] |
| `{R` | standby only: sends `*`, 21 bytes from 700h, `C` and the 8-bit sum [UNIT] |

Outside standby, `{S` returns the phase code and `{R` returns `{`.

**Warning (firmware bug):** if `{` is followed by any byte other than `L`, `S` or `R`, the code at 0147h-0153h enters a loop with no exit (the `jne` at 0153h goes back to 0147h with the same AL). The unit hangs until it is switched off. The same happens if the read falls **between** the `{` and the letter. So both must go together and away from the moment of the read: send an ESC, note when the answer starts, and send the command in the middle of one of the next 200 ms intervals. Checked byte by byte in the ROM; the hang was not provoked on the unit.

**Timing.** The unit reads **one byte every 200 ms** (measured: 200.07 ms) and the SCC2691 holds only a few bytes. Send one key at a time, about 0.45 s apart. During `{S`, each byte has a deadline of a fraction of a second.

### 12.2 SIMCHECK to PC

Records end with CR (0Dh). Not all of them carry an LCD position: for the loose fields (`s`, `t`, `z`, `d`) it depends on the phase. The clock (`t`) is sent by the interrupt and **may fall in the middle of another message**.

| Letter | Contents |
|---|---|
| `a` | cursor position (80h = line 1, C0h = line 2), followed by the text |
| `b` | symbol set loaded (`1` or `2`), repeated |
| `c` | event: `00` clears the screen in standby, `11` clears line 2, `88` screen with a setup value or template, `55` end of a SINGLE BIT pass, `44` end of AUTO-LOOP |
| `d` | bit map: symbol (+30h) and count (+30h); symbol 7 = good. With the 40-BIT PORT the count is **not** the number of chips |
| `e` | error code, repeated: `1` no memory, `2` wiring, short or address, `3` bad bit, `4` speed limit, `5` Presence Detect |
| `f` | soft errors, binary, repeated |
| `g` | bit map on the display, from column 8: `F` = fault, `_` or 07h = no fault |
| `k`, `r` | Relative Spikes and Relative Refresh, repeated |
| `l`, `x` | start and end of a phase (60Eh, binary), repeated |
| `m` | module, repeated: `0` 30-pin SIMM, `1` PS/2, `2` AST, `3` x16, `5` chips in the adapter, `6` 40-BIT PORT, `7` SRAM |
| `q` | SINGLE BIT: bit (+30h) and state: `?` testing, 07h good, `F` fault |
| `s` | speed, for example `105nS` |
| `t` | time: `t0:05.0` in full, `t.2` tenths only, `t00` reset |
| `u` | part of the module under test, as text: `B1>Byte1` (bank and byte) or `D00-08` (PS/2) |
| `v` | voltage code (section 10), repeated; `voo` = off |
| `w` | full-screen text |
| `y` | AUTO-LOOP or bit counter |
| `z` | size, for example `64Kx8` |

`e4` and `e5` were only seen in the code. `e1`, `e2` and `e3` showed up in the emulator, with memory missing, shorted and with one bad bit.

### 12.3 What the LCD shows but the serial port does not send [ROM]

Text is copied to the serial port only while variable 641h is 1. All 290 places in the code that write to the LCD were checked one by one in the emulator: out of 297 texts, **252 are always sent, 29 are never sent** and 16 depend on the path. Never sent:

| Screen | Where |
|---|---|
| the whole TEST FLOW menu | 08E5h to 09F3h |
| ON/OFF of EDO SETUP | 0C70h |
| X36/X40 choice | 1389h |
| "SPEED DRIFT" | 980Fh |
| "CONTINUE (ERROR)" | AE96h |
| "now switching..." | E338h |
| "SIZE IS .. NOT .." | A0F8h |
| "STATIC RAM TESTER IS ON" | 5B5Bh |
| "READING:", "Code", "40:", "OK" and the size arrow | 337Ah, 6101h, B5ECh, B675h, B658h |
| power-up error messages | FDC8h, FDE9h, FE08h |
| letters N and P of MODE | FC8Ah, FCB8h |

SIMCHECK Link draws these screens by itself, following the keys.

## 13. Expansions and adapters

- **40-BIT PORT** (72-pin SIMM): detected by writing DFh/FDh to 8255 no. 2 and reading it back. [ROM]
- **DIMM, DRAM card, PS/2, AST, x16, ZIP, x1/x4 and DIP adapters**: they change the standby message. [ROM]
- **SRAM tester**: detected at boot; it has its own key handlers (region 5800h-6D60h). Its ports and socket pinout are in section 9 of the [adapter guide](SIMCHECK_ADAPTERS_en_v1.08.md). [ROM][UNIT]
- **32-pin SIP ZIF socket**: pin 31 = AUX1, pin 32 = mirror of Vdd. [MAN]
- **Current measurement:** test points where 1 V = 1 A. [MAN]
- When testing with the 40-BIT PORT, the firmware names the chip as `Bn>Byte k` and lists the pins of each byte (texts 5162h-528Eh). [ROM][MAN]

### 13.1 50-pin expansion connector [MAN]

| Pins | Signal | Pins | Signal |
|---|---|---|---|
| 1, 2 | 9 V unregulated | 29-36 | PD0-PD7 |
| 3, 4 | +5 V | 37 | GND |
| 5 | GND | 38 | -CAS9 |
| 6-18 | multiplexed addresses MA0-MA11 (6=MA0, 15=MA8, 18=MA11) | 39 | -WR |
| 19 | IO/-M | 40, 41 | -W, +W |
| 20, 21 | PA0, PA1 | 42 | -CAS |
| 22 | -RD | 43 | GND |
| 23 | -RCIIR | 44 | -RAS |
| 24 | CS_TIM | 45 | DATA_LD |
| 25 | PIO1 | 46 | RESET |
| 26 | REG4 (voltage) | 47 | GND |
| 27 | GND | 48, 49 | PCK, INTR |
| 28 | -SIMR | 50 | GND |

The individual assignment of pins 7 to 14 could not be extracted from the manual: check the original page before soldering anything.

## 14. Main routines

The names are mine, in Portuguese; the listing created by `desmontagem/gera.py` uses the same ones.

| Address | Name | Description |
|---|---|---|
| 00CCh | Serial_Envia | AL -> SCC2691 |
| 00E3h | Serial_EnviaHex | sends a byte in hex |
| 0117h | Serial_EnviaString | sends a string |
| 012Fh | Serial_ComandoChave | commands {L {S {R (WARNING: endless loop on any other byte) |
| 015Dh | Serial_RecebeSetup | {S: receives the setup |
| 01BCh | Serial_EnviaSetup | {R: sends the setup |
| 01FBh | Serial_TeclaRemota | '0'=ESC '1'=F1 '2'=F2 '3'=F3 '{'=command |
| 026Bh | Serial_Recebe | receives a byte |
| 029Ah | PC_Msg_Fase | message l: test phase |
| 02E1h | PC_Msg_Erro | message e: error |
| 033Ch | PC_Msg_Tipo | message m: module type |
| 0397h | PC_Msg_LimpaTela | message w: clear screen |
| 03ABh | PC_Msg_PosCursor | message a: cursor position |
| 03C4h | PC_Msg_CGRAM | message b: CGRAM set |
| 03E1h | PC_Msg_Texto | message g: text |
| 03F5h | PC_Msg_Fim | CR, end of record |
| 0409h | PC_Msg_Evento | message c: event |
| 051Ah | I2C_Start | I2C start |
| 0533h | I2C_EnviaByte | I2C sends a byte |
| 054Fh | I2C_RecebeByte | I2C receives a byte |
| 057Bh | I2C_Stop | I2C stop |
| 058Dh | NVRAM_Carrega | loads the setup: signature BFh; 26 bytes to 0700h |
| 0616h | NVRAM_GravaByte | writes a byte: AL=address, AH=data |
| 065Ch | NVRAM_SalvaSetup | saves the setup |
| 06BAh | I2C_SCL1 | SCL high |
| 06DEh | I2C_SCL0 | SCL low |
| 0706h | I2C_SDA1 | SDA high |
| 072Ah | I2C_SDA0 | SDA low |
| 07A2h | I2C_LeSDA | reads SDA |
| 09B8h | Menu_MostraSkip | menu: shows the skip flags |
| 0CA2h | DUT_Liga_40h | port 40h bits 2-3 = 1 |
| 0CB7h | DUT_Desliga_40h | port 40h bits 2-3 = 0 |
| 1270h | Detecta_Porta40Bits | detects the 40-bit port: DFh/FDh echo on the expansion 8255 |
| 359Ch | Detecta_AdaptadorDIMM | detects the DIMM adapter |
| 5941h | SRAM_Detecta | detects the SRAM tester |
| 5ACBh | Tecla_SRAM | SRAM key handler |
| 5B40h | SRAM_Modo | SRAM mode |
| 8000h | RESET_Inicio | reset entry: ports, RAM test, vectors, LCD, self-test |
| 817Dh | Voltar_Standby | back to standby: ESC target; resets the stack |
| 81A6h | LacoStandby | standby loop |
| 82EFh | Standby_Animacao | standby animation: blinking arrow |
| 8320h | Teste_BASIC | BASIC test: F1 in standby |
| 8B30h | Teste_EXTENSIVE | EXTENSIVE test |
| 908Bh | Teste_March | March test |
| 92BAh | Teste_RelRefresh | Relative Refresh test |
| 9346h | Teste_RelSpikes | Relative Spikes test |
| 9478h | Teste_AutoLoop | Auto-Loop test: phase 40h |
| 98C1h | Teste_BitUnico | Single Bit test |
| A6B3h | Tela_Tamanho_z | size screen |
| A766h | Tela_Setup | setup screen |
| AB6Ch | ISR_Unica | 200 ms timer: clock, keyboard and serial. All 256 vectors point here |
| AC0Ah | Tecla_Standby | standby key handler: AL 1=F1 2=F2 3=F3 4=ESC |
| AC6Fh | Tecla_DuranteBasico_ini | key handler at the start of BASIC |
| AC8Fh | Tecla_DuranteBasico | key handler during BASIC: F2 = speed override |
| AE4Fh | Tecla_Generica | generic key handler: F1 faster, F2 slower, ESC exits |
| AED2h | Tecla_PosErro | key handler after an error: F2 = continue in supervisor mode |
| B022h | Tecla_MenuF2 | F2 menu keys: F1=Test Setup F2=Diagnostic F3=Test Flow |
| B68Ah | Menu_F2 | F2 menu |
| B6D5h | Codigo_Diag_1 | diagnostic code, step 1: waits for F2 |
| B6F8h | Codigo_Diag_2 | diagnostic code, step 2: waits for F1 |
| B722h | Codigo_Diag_3 | diagnostic code, step 3: waits for F3 |
| B759h | Tecla_MenuDiag | diagnostic menu keys: F1=Vol/Spd F2=Data path F3=Supervisor |
| B843h | Tecla_DataPath | Data Path key handler |
| B88Eh | Tecla_Diag_B88E | diagnostic key handler |
| B8F7h | Tecla_Supervisor | supervisor keys: F1=on F2=off F3=toggles [683h] |
| BBAAh | DUT_Copia256K | copies 256 KB, 4000h <-> 8000h |
| BC7Eh | LCD_Dado | LCD data: BH; mirrored to serial |
| BCB7h | LCD_ComandoRapido | LCD fast command |
| BCCCh | LCD_Comando | LCD command |
| BCE3h | LCD_Inicializa | LCD initialization |
| BD29h | PortaB_Saida | port B as output: 8255 mode 88h |
| BD4Fh | LCD_Limpa | LCD clear |
| BD96h | LCD_PosCursor | LCD cursor position: CL = DDRAM address |
| BDBCh | LCD_CarregaCGRAM | loads the CGRAM: BX = 64-byte table |
| BDDFh | LCD_ImprimeE_PC | prints on the LCD and sends to the PC |
| BDE9h | LCD_Imprime | LCD print: DS:DX; DFh = encrypted text |
| BEF2h | Relogio_Zera | clears the clock |
| BF0Eh | Relogio_Conta | clock: +0.2 s per interrupt |
| BFB2h | Atraso_CX | delay by CX |
| BFB5h | Atraso_AX | delay by AX |
| BFC1h | Espera_Ticks | waits AL x 200 ms |
| BFD4h | Menu_Alterna2Telas | alternates two menu screens: DX and CX |
| C0F9h | RAS_Normal | normal /RAS |
| C125h | CAS9_Inativo | /CAS9 inactive |
| C14Bh | CAS9_Ativo | /CAS9 active |
| C174h | CAS_Inativo | /CAS inactive |
| C195h | CAS_Ativo | /CAS active |
| C1B6h | W_PeloHardware | /W driven by the hardware |
| C1CBh | W_Ativo | /W active |
| C1ECh | W_Inativo | /W inactive |
| C222h | RAS_Ativo | /RAS active |
| C24Eh | Vdd_Bit3_Zera | clears the Vdd bit 3 |
| C298h | Vdd_Bit3_Liga | sets the Vdd bit 3 |
| C36Eh | Sel_Ciclo_40h | CL -> port 40h bits 4-7 |
| C432h | Mostra_Velocidade | shows the speed |
| C66Dh | Define_Tensao | sets the voltage: AL = code |
| C75Dh | Mostra_Tensao | shows the voltage |
| C809h | Som_Tom | tone: PIT channel 2, divisor AL |
| C81Ah | Som_Erro | error sound |
| C84Dh | Som_Bip | beep |
| C863h | Som_BipAgudo | high beep |
| C8DDh | Define_Velocidade | sets the speed: AL = index -> port 60h |
| C9ABh | Verifica_LimiteVelocidade | checks the speed limit |
| E0A0h | Diag_VoltVelocidade | sweeps 8 voltages x 15 speeds |
| E119h | Diag_DataPath | Data Path diagnostic |
| E237h | Diag_Supervisor | Supervisor diagnostic |
| E2C1h | Diag_Sinais | forces -CAS/-RAS/-CAS9/-W |
| E311h | Diag_PA18_PA19 | PA18/PA19 diagnostic |
| E410h | Diag_PedeCodigo | asks for the diagnostic code |
| E425h | Demo | demo: F3 in standby |
| E666h | Demo_Tela | demo screen |
| F101h | ChipHeat_Sub | Chip-Heat subroutine |
| F38Ch | Teste_VoltBounce | Voltage Bounce test |
| F67Ch | Teste_March_Pre | March test, preparation |
| FAA3h | Teste_PageMode | Page Mode test |
| FD8Dh | Verifica_PAL_U9 | checks PAL U9: CS:0000 must be 88h |

## 15. Still open

- Inner loops of the tests (march, refresh, spikes, speed measurement, size detection).
- Bit 7 of port 20h and bits 2-3 of port 40h.
- Accesses to other ports at 2F73h, FBE3h and FD66h.
- Many RAM variables.

To settle the latches, the short way is the F2 diagnostic (DATA PATH) with an oscilloscope on pins 38, 40, 42 and 44 of the 50-pin connector.

## Appendix - error and warning messages

EPROM address, LCD line 1 and line 2. The firmware fills in the blanks with the value it found.

```
3B3C  CONTINUE (ERROR)
3C49  BYTE TEST FAULT
3F02  ERROR: 256K      | BYTE TEST FAULT
3F21  ERROR: 1M        | BYTE TEST FAULT
4093  ERROR:           | WRONG SIZE
40B7  ERROR: ONLY 64K! | CHECK PIN A8
40D7  ERROR: LINE A8   | IN
40ED  ERROR: LINE A9   | IN
4103  ERROR: LINE A10  | IN
4119  ERROR: LINE      | IN
4136  LIMIT:SOFT ERR>
4147  LIMIT:REL.REF.<
4158  LIMIT:R.SPIKES<
4169  ERROR:STUCK BITS | IN BANK:
4183  ERROR:ADDR. LINE | IN BANK:
419D  ERROR:WRONG SIZE | IN BANK:
41B7  ERROR: SHORT/S   | AT:
41CC  ERROR: SOFTWARE  | CODE 2
41E4  ERROR: ADDRESS   | LINES OF BIT 9
4204  ERROR:BIT 9 SIZE | CHECK A8-A11
4222  ERROR:AST PARITY | BITS FAILURE
4240  ERROR:CHECK PAR- | ITY BIT 17,26,35
4262  ERROR:x16 MODULE | UNEQUAL BYTES
4281  ERROR:x16 MODULE | -WRONG SIZE
42E2  MODE ERROR: ONLY |  PART IS EDO
4300  ERROR: SOME EDO  |     IN
4315  ERROR: MISSING   | EDO IN
434F  ERROR: -OE STUCK | AT ZERO
4368  TOTAL FAILURE
437D  ERROR:           | DATA BIT/S SHORT
4397  ERROR:           | BAD/SHORTED BITS
4400  ERROR: CHECK -W  | OR -RAS LINES
4421  ERROR: CHECK -W, | -RAS, -CAS LINES
446D  ERROR: PRESENT   | DETECT MISMATCH
44C1  ERROR:  PRD=     | BUT SET_PRD=
4659  ERROR: SPEED IS  | ABOVE LIMIT
46AD  Warning:A9 short | to A10 (P18-P19)
46CF  Warning:A9 short | to A11 (P18-P24)
46F1  Warning:A10short | to A11 (P19-P24)
4E5F  ERROR: NOT A PS2 | OR CHECK -CAS1/3
4E81  ERROR:NOT 30-PIN | MODULE OR A CHIP
4EA3  ERROR:NOT AN AST | OR CHECK -CAS3
4EC3  WARNING: short - | CAS-CAS9 (P2-28)
4EE5  ERROR: NOT 1Mx18 | OR CHECK A10
50F0  Selftest: error  | BAD RAM code 100
5112  ERROR:           | ADDRESS LINES
512B  ERROR: NO MEMORY |   OR MAJOR FAULT
514D  ERROR:           | NO MEMORY
5382  SETUP ERROR:  NO | 40-BIT PORT!
53A2  ERROR:x40 MODULE | WITH N/C PIN-48
53C3  ERROR:STUCK PAR- | ITY BITS W/O CAS
53E5  ERROR:ADDRESS IN | ALL MODULE OR b5
5407  ERROR:NO RAM IN  | DATA BYTES b1-b4
5429  ERROR IN
5434  SOFTWARE TRAP:   | UNKNOWN COMMAND
54DC  SERIAL ERROR     | CHANNEL CLOSED!
5550  WARNING:   NVRAM | WAS NOT DETECTED
5571  WARNING:   NVRAM | SETUP FAILED!
```
