# SIMCHECK II serial protocol (ROM 1.55) - v1.01, 2027-01-01

Worked out by reading ROM 1.55 and the original 2.10 program (`sim2e.exe`). **Never tested on a unit.**
"ROM" = the ROM's own transmit routines were run in an emulator; "read" = only read in the code.

## Serial line
19200 bps, 8 data bits, no parity. The original program sets 2 stop bits and raises RTS.

## PC to unit
| Sent | Effect | Source |
|---|---|---|
| `{V` + v v + CR | replies `v v CR` with the ROM version (0x9B = 1.55). v = 0xD1 (program 2.09) | ROM |
| `{N` + v v + CR | replies with the `[n` message (serial number) | ROM |
| `[r0` CR | replies `[a` (version) and starts mirroring what it does | read (reply: ROM) |
| `[r1` CR | same as pressing F1 | read |
| `[r4d1` CR | shows the program version on the display and proceeds as F1 (ROM 0x80 or later) | read |
| `[r2` / `[r3` | enter and leave remote setup | read, not used by our program |
| `[r1xx`, `[r2xx`, `[r5xx`, `[r6xx` | remote settings (chip type, speed and others) | only partly understood, not used |

The ROM handles `{` and `[` in the same receiver.

## Unit to PC
Each message is `[`, a letter, data of known size and CR. The data is binary (0x0D may appear inside).

| Message | Data | Meaning | Source |
|---|---|---|---|
| `[a` | 1 byte | ROM version (155 = 1.55) | ROM |
| `[n` | 2 bytes (low, high), sometimes 1 more | serial number | ROM |
| `[v` | 1 byte | voltage: V = byte x 0.02 + 1.22; 0 = off | ROM + program |
| `[s` | ns (1), value (2, low first) | speed; the second value is not identified | ROM + program |
| `[u` | 2 flag bytes, 2 depth bytes | detected module (bits not decoded) | ROM |
| `[f` | 2 bytes (high, low) | frequency in MHz | read |
| `[x` | 1 byte | test state (values not decoded) | ROM |
| `[e` | 1 byte | event code (same) | ROM |
| `[z` | line (1 or 2), length, zero-terminated text | display line | ROM |
| `[l` | length, text | report line | ROM |

Text outside messages is report text. The original program turns 0x1C into `:` and ignores 0x1D and `~`.

## Still unknown
- Whether the unit accepts commands back to back or needs a pause between bytes.
- The meaning of the `[x` and `[e` values and of the `[u` bits, and the order of the messages in a real test.
- Which keys besides F1 can be triggered over serial.
