# SIMCHECK serial bridge

Command line tool used for development and testing: it logs everything on the serial line (9600 8N1) and runs the commands in `.txt` files placed in `serial\envio`. With the Tabajara ROM it also talks to the monitor and to the SRAM tester socket. For normal use, prefer [SIMCHECK Link](../programa_pc).

| File | Purpose |
|---|---|
| `ponte_simcheck_v2.py` / `.bat` | the bridge (commands are listed at the top of the `.py`, in Portuguese) |
| `simmon.py` | monitor protocol |
| `soquete.py` | SRAM socket, through the 8255 |
| `chips.py` | memory table and operations |

Needs Python 3 and `pip install pyserial`. Close the bridge before opening SIMCHECK Link: both use the same port.

**Warning:** back on the standby screen, the unit tests whatever chip is in the SRAM socket and erases it. Remove the chip before `mon sai`.
