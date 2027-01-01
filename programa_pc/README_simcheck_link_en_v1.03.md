# SIMCHECK Link v1.03 (1 January 2027)

*[Versão em português](LEIA-ME_simcheck_link_v1.03.md)*

PC program for the classic **SIMCHECK / SIMCHECK PLUS** (firmware 2.54) with the serial interface module. **It is not for the SIMCHECK II yet.** Tabajara Labs, www.tabalabs.com.br.

![72-pin module during SINGLE BIT](../docs/figuras/simcheck_link_en_v1.03.png)

## How to use it

1. Attach the serial module with SIMCHECK **switched off**, then switch the unit on. It looks for the module only at power-on.
2. Double-click `SIMCHECK_Link.bat`. It needs Python 3 and installs pyserial by itself.
3. Pick the port and click **Connect**. Close any other program that is using the port first.

The original module works, and so does either of the two in [modulo_serial](../modulo_serial).

Without a unit, **Demo** plays recordings of real tests: eight 4164 chips, a 72-pin module and a 62256 SRAM. There are more in `gravacoes`; open them from the Serial tab with **Play recording**.

**Language:** the program starts in Portuguese on a Portuguese Windows and in English on any other. To change it, use the box at the bottom right.

## What it does

| Tab | Purpose |
|---|---|
| Panel | the unit's screen, the ESC, F1, F2 and F3 keys (on screen or keyboard), a drawing of what is in the socket, voltage, speed and phases |
| Test log | one record per test, with label and comment; printable report and CSV spreadsheet |
| Setup | reads the setup, saves it to a file and writes it back; chooses the phases to skip |
| Serial | shows the raw traffic, records and plays sessions |

The log is kept in `dados`, next to the program.

## New in 1.03

**The drawing follows the adapter.** Every bit takes the color of its result:

| On the SIMCHECK | The program draws |
|---|---|
| Bank Adapter | up to 9 chips, with the speed of each one |
| Single chip adapter | the chip, with its data pins |
| 30-pin module | the module and its chips |
| 40-BIT PORT | the 72-pin module, its banks and chips, and **the bad pins** |
| SRAM tester | the SRAM with data pins D0 to D7 |

**Details of the part under test.** Capacity, organization, parity, banks and RAS lines, EDO, the Presence Detect code and whether it matches the size, cold and hot speed, test voltages. For SRAM: number of pins, Taa and Tace access times, lowest working voltage and whether it holds data at 2.0 V.

**Screens that SIMCHECK does not send.** The whole TEST FLOW menu, for instance, only showed on the unit. The program now rebuilds those screens from the keys you press in it. To see the right values, read the setup first, on the Setup tab.

**Partial test warning.** If SHORT BASIC is on, the result reads PASSED (PARTIAL TEST).

## Good to know

- **The number of chips on a module is deduced.** SIMCHECK does not count chips; the program works it out from the size and the banks. When more than one layout is possible, click the drawing to see another.
- **Use the program's keys in TEST FLOW.** If you press the ones on the unit, the program cannot know which key it was, and says so.
- **A key takes up to 0.6 s to respond.** The unit reads the serial link every 200 ms, and the program waits 0.45 s between keys so that none is lost.
- **"No signal" during Page Mode is normal:** the unit stops sending for a few seconds.
- **Do not press ESC during the error beep:** the unit tells which chip failed only after the beep.
- **Reading or writing the setup** sends an ESC first, to get in step with the unit. That is why it only works in standby.
- **"SERIAL ERROR CHANNEL CLOSED" on the unit:** noise or a moved cable made it close the link. Switch it off and on.
- **Do not test EEPROM or NVRAM on the SRAM tester:** the test writes over the contents.
- `gera_exe.bat` builds an `.exe` for PCs without Python.

## Tests

- **On a unit:** the Bank Adapter with 64K chips, a 72-pin module (16 MB EDO) on the 40-BIT PORT, and 32K and 128K SRAMs. Reading **and writing** the setup were also checked on a real SIMCHECK.
- **Menus:** a robot walked through 67 screens of the emulated 2.54 ROM and compared the display with the program. One difference is left: the ON or OFF of EDO SETUP, which the unit does not report and the program shows as "?".
- **Test runs:** 3,448 messages compared with the emulated display, 45 differences, almost all of them timing (the serial message comes before the display changes).
- **Not tested with real parts yet:** a faulty module or SRAM, a module with parity, the PS/2 and AST adapters.

CC BY-NC 4.0 license. No warranty.
