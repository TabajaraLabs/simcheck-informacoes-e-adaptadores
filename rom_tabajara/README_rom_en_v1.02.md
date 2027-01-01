# Tabajara ROM for SIMCHECK 2.55 (patched firmware 2.54)

Current version: **2.55** (build T1.02, 2027-01-01). Burn it to a 27C512 and fit it in U8.

The firmware belongs to INNOVENTIONS and **is not distributed**. Only the [IPS patch](simcheck255_tabajara_T1.02.ips) and the source are here.

## Making yours

1. Read your 2.54 EPROM (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`) and keep the original.
2. Apply the patch to a copy (Lunar IPS or Floating IPS).
3. Check the result: md5 `222c9344ad9537466a344addebc6fa64` (16-bit sum E800).

To build from source (Python 3 and GNU binutils for x86): `python3 fonte/monta_t.py your_rom.bin out.bin out.ips`

## Changes from 2.54

- F3 on the standby screen: bench tests for the 32-pin connector and the Bank Adapter, in place of the DEMO.
- `{L` over serial returns the version; `{M` enters a monitor (standby only). The LCD shows `TABAJARA MONITOR / ESC = EXIT`.
- A lone `{`, or one with an unknown letter, no longer hangs the unit.
- A serial line error no longer closes the link until power off.
- Screens that were not sent over serial now are.
- The boot screen shows `SIMCHECK Ver2.55`, with no extra delay. Texts are in English only.

## Monitor

9-byte frame (command, offset, segment, count, extra, zero sum): identify, read, write, ports, call routine, change speed (up to 38400) and exit. The PC side is in [ponte/simmon.py](../ponte/simmon.py).

## Tested and not tested

- On a real unit with 2.55: identification, monitor, and reading and writing the SRAM socket with SIMCHECK Link 1.06.
- **Not yet checked on a real unit:** the F3 bench tests in this version and the old screens with the 72-pin module.
- The monitor uses free RAM from 0800h (the unit has 8 KB).
