# How SIMCHECK tests memory

*Why each test exists, how it is done and how it works. SIMCHECK / SIMCHECK PLUS (INNOVENTIONS) firmware 2.54. Tabajara Labs, January 2027.*

This comes from a disassembly of the ROM. The main loops were then run in an emulator of the tester, to see what each one really writes, reads and does to the power supply. Each section says how far it was verified. Nothing here was measured with an oscilloscope, and the Tabajara 2.55 ROM did not change the tests.

## 1. Before the tests: how a DRAM fails

Each DRAM bit is a **tiny capacitor** with a transistor as a switch. Charged means one state, discharged the other. Three consequences explain almost every test:

1. **The capacitor leaks.** If nobody reads and rewrites the cell from time to time (*refresh*), the bit is lost. Heat increases leakage.
2. **The charge is small.** To read it, an amplifier compares the cell with a reference. Unstable voltage or noise can make that comparison go wrong.
3. **Cells are neighbours, arranged in rows and columns.** The address goes in two halves (**RAS** for the row, **CAS** for the column). There can be stuck bits, cells that change when a neighbour is written, open or shorted address lines.

That is why a chip can pass a simple test and crash the computer half an hour later. SIMCHECK keeps tightening the conditions.

## 2. The sequence

| Order | On screen | What it looks for |
|---|---|---|
| 1 | BASIC | missing chip, wiring, size, width, speed, dead bits |
| 2 | VOLTAGE-CYCLING | faults that only show at one voltage or cycle type |
| 3 | FAST PAGE MODE | fast access within a row |
| 4 | VOLT-BOUNCE | cells that cannot cope with voltage changing between write and read |
| 5 | MARCH UP/DOWN | stuck bits, addressing and interference between addresses |
| 6 | Rel. Refresh | how long a cell holds its data |
| 7 | Rel. Spikes | how much supply abuse the chip takes |
| 8 | CHIP-HEAT | heats the chip by using it |
| 9 | F.T. | checks again, with the chip hot |
| after | AUTO-LOOP | repeats forever, varying patterns and voltage |

BASIC runs with F1. Steps 2 to 9 are the **EXTENSIVE** test. Any step can be skipped in the setup menu.

The "patterns" below are 16-bit hexadecimal values. For example, `55AA` alternates 0 and 1 between neighbouring bits (a checkerboard) and `F00F` alternates in groups of four.

## 3. BASIC

**Why:** before testing in depth you need to know whether there is memory there, how big, how many bits and how fast. It also catches gross defects.

**How it is tested:**

- **Is anyone answering?** Fills 64 KB with zeros and reads. If everything comes back as 1, nothing answered.
- **Size and addressing:** writes different marks at addresses that differ by a single address bit. If one lands on top of the other, that bit does not exist in that chip, or the line has a problem.
- **Width:** finds how many bits answer and whether there is a parity bit.
- **Speed:** starts with a fast cycle, writes and reads a block; if it fails, moves to the next, slower cycle, until it passes. It does this at 5.0 V and 4.5 V and keeps the worse result.

**How it works:** memory that is not there does not return what was written, and a missing address bit makes two addresses fall on the same cell. Speed is a search for the shortest time at which data still comes back right.

*Verification: presence check and speed search read in the code. Size and width understood only in outline.*

## 4. VOLTAGE-CYCLING

**Why:** a marginal chip may work at 5.0 V and fail at 4.5 or 5.5 V, the limits of a 5 V supply with 10% tolerance.

**How it is tested:** the ROM has a **table of steps**, one per size family. Each step gives three things: voltage (4.5, 5.0 or 5.5 V), bit pattern and cycle type. Small modules get about 12 steps, with patterns such as `0000`, `FEFE`, `55AA`, `CC33`, `FFFF`, `F00F`, `C33C`, each at one voltage. Large modules get fewer steps, each repeated with four timings.

In each step the voltage is set, memory is filled, copied in blocks from one place to another (small modules also get a pause of a few milliseconds) and finally compared with the pattern.

**How it works:** the block copy uses the processor's repeat instruction, reading and writing with no gaps. If a cell returns a wrong bit along the way, the error travels with the copy and shows up in the final comparison.

*Verification: voltages, patterns and order observed in the emulator. What each "cycle type" changes electrically was not decoded, since it depends on the tester's PAL logic.*

## 5. FAST PAGE MODE

**Why:** boards use page mode to read several columns in a row without resending the row address. A chip can work in normal access and fail in this mode.

**How it is tested:** row by row, writes 256 columns with values 0 to 255, checking them. Then holds **RAS** active (the row stays "open") and reads the 256 columns changing only the column.

**How it works:** since each column holds a different value, a swapped column, a delay or a row that does not stay open shows at once. The screen reports the error with a letter and the position.

*Verification: read in the code. Skipped for small modules and some types.*

## 6. VOLT-BOUNCE

**Why:** this is the case voltage cycling does not cover. There, writing and reading happen at the same voltage. In real life the supply may be at one value when data is written and another when it is read, as when a drive or motor draws current.

**How it is tested:** with pattern `55AA`, in each block of 256 K addresses:

1. write at **5.5 V** and check at **4.5 V**;
2. write at **4.5 V** and check at **5.5 V**.

![Voltage bounce](teste_bounce_en.png)

**How it works:** the charge stored in the cell depends on the voltage at write time, and the amplifier's reference depends on the voltage at read time. Writing high and reading low, or the reverse, is the worst pairing within the range.

Modules with parity get extra passes for the ninth bit. On very slow 64K memory the test is skipped (the screen says `NO V.B.-SLOW 64K`). There is also an additional routine for certain 72-pin SIMMs, which was not studied.

*Verification: sequence of voltages, writes and compares observed in the emulator.*

## 7. MARCH UP/DOWN

**Why:** the classic memory test. It catches bits stuck at 0 or 1, bits that cannot change, swapped or duplicated addresses and writes that alter another location.

**How it is tested:** at 5.0 V, fills everything with `55AA` and makes four passes:

| Pass | Direction | At each location: reads and checks | and writes |
|---|---|---|---|
| 1 | up | `55AA` | `AA55` |
| 2 | up | `AA55` | `55AA` |
| 3 | down | `55AA` | `AA55` |
| 4 | down | `AA55` | `55AA` |

Between blocks the program sweeps memory, reading spaced locations, to keep it refreshed.

**How it works:** each location is read **before** being overwritten. If an earlier write damaged a location further ahead, the "march" gets there and finds the wrong value. Going up and down catches interference in both directions. Every bit is seen as 0 and as 1.

Modules with parity get a pass with `FFFE`, and some module types one with `CC33`.

*Verification: the four passes observed in the emulator.*

## 8. Rel. Refresh

**Why:** it measures retention margin. A chip can be within specification and still hold its charge far less than others, a sign of ageing or poor manufacture.

**How it is tested:** writes the pattern, **waits doing nothing** and checks. If it passes, doubles the wait and repeats, up to 8 times. The waits are 128, 256, 512 and so on up to 16384 delay units, roughly from a tenth of a second to more than 10 seconds. A chip normally only has to guarantee a few milliseconds.

**How it works:** the score is the number on screen. **1** means it failed at the first wait; **9** means it passed all of them. It is a comparative score: it raises no error unless you set a minimum (`LIMIT:REL.REF.<`).

The test only looks at the first 256 K addresses, as a sample.

*Verification: waits observed in the emulator. The duration in seconds is estimated from the loop and processor clock, not measured.*

## 9. Rel. Spikes

**Why:** it rates how much supply noise the chip takes without losing what it stores.

**How it is tested:** there are 9 levels. At each one it writes the pattern, shakes the supply N times (N is the level), returns to 5.0 V and checks.

| Level | The supply alternates between | Length of each step (units) |
|---|---|---|
| 1 to 3 | 3.6 V and 5.5 V | 1, 3, 5 |
| 4 and 5 | **Vdd cut** and 5.5 V | 7, 9 |
| 6 to 9 | **Vdd cut** and **6.5 V** | 11, 13, 15, 47 |

![Rel. Spikes](teste_spikes_en.png)

**How it works:** each level is harsher than the one before: more pulses, longer and with a bigger swing. It stops at the first level that damages the data. The score goes from 1 to 9, higher is better, and also accepts a limit (`LIMIT:R.SPIKES<`).

The high levels go outside the specification **on purpose** (6.5 V and supply cut). It is a test for comparing chips. The cut takes Vdd to something around 1.5 V, a figure from hardware analysis that was not measured.

*Verification: levels, voltages and durations observed in the emulator. The drawings are schematic, not to time scale.*

## 10. CHIP-HEAT (the "heat soak")

**Why:** many faults only appear when the chip is hot, because heat increases leakage and changes internal delays.

**How it is tested:** the tester has no resistor or oven. It **keeps the chip working non-stop**: copies 256 KB blocks back and forth for about **20 seconds**, and for most sizes another 20 seconds with a different cycle type.

**How it works:** a DRAM draws power mainly when accessed. Continuous access is the highest possible consumption, and the chip heats itself. **Nothing is checked** during heating: verification follows, in F.T.

*Verification: copy loop observed in the emulator; the 100 "ticks" of 200 ms per phase were read in the code. The temperature reached was not measured. Some module types use a variant with up to four phases.*

## 11. F.T. (final test)

**Why:** to make use of the chip while it is still hot.

**How it is tested:** at 4.5 V, measures speed again and runs one more round of patterns.

**How it works:** hot chip plus low voltage is when it is slowest. If it was marginal, it shows here.

*Verification: read in the code.*

## 12. AUTO-LOOP

**Why:** some defects depend on **content**: the cell only fails with a certain combination of surrounding values. Those only show up by insisting, sometimes for hours.

**How it is tested:** endless passes, until you press ESC.

- Voltage alternates between 4.5 and 5.5 V every 16 passes.
- Even and odd passes use two different generators: one repeats blocks of various sizes with the value and its inverse; the other builds a 16-word design, choosing pattern or inverse in each word, and spreads it through memory.
- After checking, it inverts everything and repeats.

**How it works:** by changing block sizes and the design, each cell ends up seeing many different neighbourhoods. The screen shows the pass number (`LOOP#`).

*Verification: structure read in the code.*

## 13. Not studied yet

- The single-bit test (F3), which tests chip by chip.
- The cycle types programmed into the tester's logic.
- The variants for 72-pin SIMMs, 40-bit port, DIMMs, EDO and the SRAM tester.
- Oscilloscope measurements to confirm times and voltages on the real unit.

## 14. Commented excerpts

Partial quotation, for teaching purposes, of the SIMCHECK / SIMCHECK PLUS firmware 2.54, rights held by INNOVENTIONS / its author, David Y. Feinstein. Names and comments are ours.

### The heart of the march

```
928F  next: cmp [di], bx          ; read what should be there (BX)
            jne  fail             ; different? defect found
            stosw                 ; write the new value (AX) and advance
            dec  cx
            jne  next             ; next location
```

### Volt-bounce

```
904E  Set_Voltage(1) + fill    ; 5.5 V: write the block
      Set_Voltage(3) + check  ; 4.5 V: check
      fill                       ; write again at 4.5 V
      Set_Voltage(1) + check  ; 5.5 V: check
```

### The doubling wait (Rel. Refresh)

```
92EA  call fill                  ; write the pattern
92F4  mov  ax, bx
92F6  call Delay_AX              ; wait BX units without touching memory
92FD  call check                ; check
9300  jne  end                    ; failed: done
9302  inc  cl                     ; passed: raise the score
9304  cmp  cl, 0Ah
9307  je   end
9309  rol  bx, 1                  ; double the wait
930B  jmp  92EA
```

### One Rel. Spikes pulse

```
937C  cmp  ch, 4                  ; levels 1-3, or 4 and up?
9381  call Vdd_cut              ; 4+: cut Vdd
9387  al=7: Set_Voltage         ; 1-3: 3.6 V
938C  mov  ax, bx
938E  call Delay_AX              ; step width
9391  mov  al, 0
9393  cmp  ch, 5                  ; 6.5 V above level 5
9396  ja   939A
9398  mov  al, 1                  ; otherwise 5.5 V
939A  call Set_Voltage
939F  call Delay_AX
93A2  dec  cl
93A4  jne  937C                   ; repeat N times (N = level)
```

## To check for yourself (addresses in the 2.54 EPROM)

| Routine | Address |
|---|---|
| EXTENSIVE sequence | 8B30h |
| Voltage cycling | 88E7h |
| Page mode | FAA3h |
| Volt-bounce | 8F55h |
| March | 908Bh |
| Rel. Refresh | 92BAh |
| Rel. Spikes | 9346h |
| Chip-heat | F101h and 9407h |
| F.T. | 868Eh |
| Auto-loop | 9478h |
| Presence and speed | D342h and D5F5h |
