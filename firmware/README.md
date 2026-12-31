# Firmware

The four processors run AM32, an open source motor controller firmware. This folder adds our board to it.

- `python3 build.py` fetches AM32 at one fixed commit, adds this board, checks the pins against the schematic and compiles. It needs git, make and `arm-none-eabi-gcc`. Results go to `build/`, which is not stored in git.
- `SISYPHUS_G431.hex` is the normal version (DShot). `SISYPHUS_G431_CAN.hex` also has CAN. It starts at another address, so it needs AM32's CAN bootloader.
- `pinmap.h` comes from the schematic (`pcbp fw pinmap`). It describes motor 1 (U1). Motors 2 to 4 are wired the same way.

## What differs from standard AM32
| Change | Why |
|---|---|
| Dead time 750 ns | The high transistor needs up to 0.56 us to switch off |
| 20 mV per ampere, divider 11, oscillator on PF0 | Our parts |
| Own temperature table | 10k B3380 thermistor with 10k to 3.3 V, one per motor |
| Current limit works on motor current | AM32 limits battery current. With a blocked motor that let 120 A flow in the simulation |

## Still open
- Compiled only. It has not run on a processor.
- Settings go in with the AM32 configurator before the first run, see "Settings the board needs" in `.pcba-workflow/design/motor-drive.md`.
- AM32 ignores the driver's fault pin (PB3). The driver switches off by itself.

AM32 is under GPL-3.0-or-later, and so are the changes in `build.py`.
