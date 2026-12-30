# Decisions

Generated. One active decision per subject.

| ID | Subject | Status | Date | Gate | Decision |
|---|---|---|---|---|---|
| D-0002 | io.usb-c | active | 2026-12-29 | G1 | No USB-C on the board. An ST-Link on a PC loads and debugs the firmware. Owner 2026-12-29: 'no real use for the usbc, lets give it up' |
| D-0004 | board.outline | active | 2026-12-30 | G0 | One board, at most 43 x 43 mm, 25.5 mm holes. Owner 2026-12-30: 'looks good. i approve' |
| D-0005 | power.tree | active | 2026-12-30 | G1 | One LMR36506 3.3 V supply for all four motors, four 470 uF capacitors at the battery pads, no clamp diode, battery plug with pre-charge resistor. Owner 2026-12-30 on the architecture card: 'looks good. i approve' |
| D-0006 | parts.first-list | active | 2026-12-30 | G1 | Parts list of G1.json as approved, including C103 as C106218 in 0603 instead of C1538, 40 V transistors with a 32 V bench limit, and J1 in the Betaflight pin order to be checked against the chosen flight controller. Owne |
| D-0007 | power.fc-pin-fuse | active | 2026-12-30 | G1 | F1 (1 A) sits only in the thin battery pin of the flight controller plug. SAFE-4 is about the main battery path, which stays without a fuse. Shown in the drawing the owner approved on 2026-12-30 |
| D-0008 | U1.land | active | 2026-12-30 | G1 | 48 pins plus the centre pad (pad 49, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0009 | U2.land | active | 2026-12-30 | G1 | 48 pins plus the centre pad (pad 49, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0010 | U3.land | active | 2026-12-30 | G1 | 48 pins plus the centre pad (pad 49, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0011 | U4.land | active | 2026-12-30 | G1 | 48 pins plus the centre pad (pad 49, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0012 | U5.land | active | 2026-12-30 | G1 | 24 pins plus the centre pad (pad 25, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0013 | U6.land | active | 2026-12-30 | G1 | 24 pins plus the centre pad (pad 25, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0014 | U7.land | active | 2026-12-30 | G1 | 24 pins plus the centre pad (pad 25, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0015 | U8.land | active | 2026-12-30 | G1 | 24 pins plus the centre pad (pad 25, ground). The package name counts only the pins; the footprint is the exact EasyEDA copy |
| D-0016 | power.bank-count | active | 2026-12-30 | G1 | Six 470 uF 35 V capacitors at the battery pads instead of the four named in D-0005: 3.6 to 3.9 A each at steady 25 A with a motor that reaches 45 A, rated 3.8 A at 105 C. Owner 2026-12-30: chose 'Six capacitors and stron |
| D-0017 | power.fc-pin-fuse-type | active | 2026-12-30 | G1 | F1 becomes C3099 (Littelfuse 0451001.MRL, 2410), which breaks 300 A at 32 V. The earlier part broke 50 A. Owner 2026-12-30: chose 'Six capacitors and stronger fuse' |
