# Decisions

Generated. One active decision per subject.

| ID | Subject | Status | Date | Gate | Decision |
|---|---|---|---|---|---|
| D-0002 | io.usb-c | active | 2026-12-29 | G1 | No USB-C on the board. An ST-Link on a PC loads and debugs the firmware. Owner 2026-12-29: 'no real use for the usbc, lets give it up' |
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
| D-0018 | R97.part | active | 2026-12-31 | G1 | 1.5k 0402 C25867, sets the trip level to 0.37 V. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0019 | R98.part | active | 2026-12-31 | G1 | 1.5k 0402 C25867, sets the trip level to 0.37 V. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0020 | R99.part | active | 2026-12-31 | G1 | 1.5k 0402 C25867, sets the trip level to 0.37 V. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0021 | R100.part | active | 2026-12-31 | G1 | 1.5k 0402 C25867, sets the trip level to 0.37 V. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0022 | C41.part | active | 2026-12-31 | G1 | 1 uF 50 V 0603 C559769 at the driver supply. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0023 | C42.part | active | 2026-12-31 | G1 | 1 uF 50 V 0603 C559769 at the driver supply. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0024 | C43.part | active | 2026-12-31 | G1 | 1 uF 50 V 0603 C559769 at the driver supply. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0025 | C44.part | active | 2026-12-31 | G1 | 1 uF 50 V 0603 C559769 at the driver supply. Owner 2026-12-31: 'Schematic approved onto the placement' |
| D-0026 | R128.part | active | 2026-12-31 | G1 | 220 ohm 0603 C22962 instead of 120 ohm. Owner 2026-12-31: chose 'Approve the small parts' |
| D-0027 | board.outline | active | 2026-12-31 | G0 | One board, at most 47 x 47 mm, 25.5 mm holes. Owner 2026-12-31 chose 'Grow to 47 x 47 mm' on the decision card 'Let the board grow from 43 x 43 mm to 47 x 47 mm?' |
| D-0028 | cooling.heat-margin | active | 2027-01-01 | G3 | 6 layers with 2 oz inner copper, removable 36 x 36 x 18 mm heatsink, 32 kHz motor switching. Calculated 30 A continuous and 45 A for 5 s at 5 m/s, nothing spare; prototypes will show whether 8 layers are worth it. Owner  |
| D-0029 | capacitor.edge-type | active | 2027-01-01 | G1 | C45, C46, C47, C50, C51 and C53 become soft-termination 10 uF 50 V X7R 1206, TDK CGA5L1X7R1H106KT0Y0S, C5159393. Same size and value. They sit near the board edge and a cracked one shorts the battery or burns R127. Owner |
| D-0030 | C45.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0031 | C46.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0032 | C47.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0033 | C50.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0034 | C51.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0035 | C53.part | active | 2027-01-01 | G1 | TDK CGA5L1X7R1H106KT0Y0S, 10 uF 50 V X7R 1206 soft termination, C5159393 instead of C5449000. Owner 2027-01-02 (local): chose 'Swap all six per board' (D-0029) |
| D-0036 | via.in-pad | active | 2027-01-01 | G3 | 0.45 mm pad on a 0.3 mm hole, resin filled and plated over. JLCPCB does this by default and free on 6 layers or more (capabilities page read 2027-01-02). No cost, so no owner choice was needed. |
