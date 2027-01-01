# SIMCHECK Link v1.02 (1 January 2027)

*[Versão em português](LEIA-ME_simcheck_link_v1.02.md)*

PC program for the classic **SIMCHECK / SIMCHECK PLUS** with the serial interface module. **It is not for the SIMCHECK II.** Tabajara Labs, www.tabalabs.com.br.

## How to use it

1. Attach the serial module with SIMCHECK **switched off**, then switch the unit on. It looks for the module only at power-on.
2. Double-click `SIMCHECK_Link.bat`. It needs Python 3 and installs pyserial by itself.
3. Pick the port and click **Connect**. Close any other program that is using the port first.

Without a unit, **Demo** plays the recording of a real test with eight 4164 chips.

**Language:** the program starts in Portuguese on a Portuguese Windows and in English on any other. To change it, use the box at the bottom right.

## What it does

| Tab | Purpose |
|---|---|
| Panel | the unit's screen, the ESC, F1, F2 and F3 keys (on screen or keyboard), chip map, voltage, speed and phases |
| Test log | one record per test, with label and comment; printable report and CSV spreadsheet |
| Setup | reads the setup, saves it to a file and writes it back; chooses the phases to skip |
| Serial | shows the raw traffic, records and plays sessions |

The log is kept in `dados`, next to the program.

## Good to know

- **A key takes up to 0.6 s to respond.** The unit reads the serial link every 200 ms, and the program waits 0.45 s between keys so that none is lost.
- **"No signal" during Page Mode is normal:** the unit stops sending for a few seconds.
- **Do not press ESC during the error beep:** the unit tells which chip failed only after the beep.
- **Reading or writing the setup** sends an ESC first, to get in step with the unit. That is why it only works in standby.
- **"SERIAL ERROR CHANNEL CLOSED" on the unit:** noise or a moved cable made it close the link. Switch it off and on.
- `gera_exe.bat` builds an `.exe` for PCs without Python. The v1.01 one was built and opened on the author's Windows PC.

## Tests

- **On a unit:** v1.01 was used by the author on a real SIMCHECK with the Bank Adapter and 64K chips, including a missing or bad chip, which the program pointed out by number.
- **In the emulator:** the screen was compared with the LCD of ROM 2.54: 3,448 messages, 48 differences, almost all of them timing (the serial message comes before the LCD changes).
- **Setup:** reading was checked on a unit. Writing was only checked on a simulated unit: **save your setup to a file before writing**.
- v1.02 changes the language and the messages; the communication is the same as in v1.01.

CC BY-NC 4.0 license. No warranty.
