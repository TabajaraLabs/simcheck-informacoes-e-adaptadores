# SIMCHECK Link v1.07 (2027-01-01)

**Without Python:** GitHub has a ready-made Windows executable, `SIMCHECK_Link_v1.07.exe` (built on 2027-01-01 with `gera_exe.bat`). It is not signed, so Windows or your antivirus may warn about it.

## New in 1.07: SIMCHECK II tab (experimental)
Built from the 1.55 ROM and the original program, **with no SIMCHECK II to test it on**. It was only tested against a simulated unit.

1. Choose the port at the top and use **Connect the II** (19200 bps). The top "Connect" button is still for the classic SIMCHECK.
2. The tab shows the unit display, version, serial number, voltage, speed and the report. **Start (F1)** starts the test.
3. **Demonstration** fills the tab with made-up values, no unit needed.
4. If you try it on a real II, use **Save received bytes** and send us the file: that is what lets us fix whatever is wrong.

The protocol is described in `SIMCHECK_II_protocol_v1.01.pdf`.


Run `SIMCHECK_Link.bat` (Python 3 and `pip install pyserial`), or build an .exe with `gera_exe.bat`. The Panel, Log, Setup and Serial tabs work as in 1.03 ([1.03 manual](arquivo/README_simcheck_link_en_v1.03.md)). With the **original ROM** the program works as before.

## Read and write tab

Requires the **Tabajara ROM** (T1.00 or newer) and the SRAM tester fitted before power on.

- Families: NVRAM, clock with NVRAM, parallel EEPROM, FRAM/nvSRAM and SRAM.
- Read to file, write a file and verify. Before writing, the current contents are saved to `dados/copias`.
- Clock: read it and set it from the PC. Battery: only on chips that can report it.
- Retention in two steps: **Prepare** (saves the original and writes a pattern), remove the chip and wait, then **Verify** (compares and restores the original).
- Align the chip to the bottom of the socket; the program shows where pin 1 goes.

## Keep the unit reserved while a chip is in the socket

On the standby screen SIMCHECK tests whatever is in the SRAM socket, and the test **erases it**. So the program keeps the unit reserved (in the ROM monitor) while this tab is in use:

1. Start with the **socket empty** and the unit on the standby screen.
2. Click an operation. The program asks for an empty socket, reserves the unit and only then asks for the chip.
3. Do as many operations and chip swaps as you like. The socket is powered off in between.
4. **Remove the chip**, then click **Release the unit**.

Do not press ESC on the unit with a chip in the socket. Only remove a chip with the SRAM power LED off.

## Test status

| Chip | On a real unit | In this tab |
|---|---|---|
| 128K SRAM | 1.04 showed the erase problem | 1.05: written and verified again 3.5 min later, equal. 1.06: checked on the bench |
| 62256, DS1225, DS1230 | passed (through the serial bridge) | simulated unit only |
| Clocks, EEPROM, FRAM | not yet | simulated unit only |

In the first session with a 62256 one write failed with unknown cause; it did not happen again. Always check the result.
