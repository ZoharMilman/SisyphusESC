# Do all parts fit on 43 x 43 mm?

**Barely.** With room kept for the heavy copper, 43 x 43 mm is 88 to 90 % full and the program never found an arrangement without an overlap. 45 x 45 mm is about 80 % full.

`pack.cpp` places every part's courtyard (its keep-clear outline) at random and improves the arrangement for about 30 seconds. Rules: transistors under a 36 x 36 mm heatsink; processors, drivers and connectors on the other side; wire pads and connectors at the edge; each motor in its own quarter; screws clear on both sides; the distance groups of the constraints file. Every transistor is enlarged by 1.5 mm in both directions to stand for its copper. The debug connector sits on the snap-off section and is left out.

| Board | Parts | Fill, transistor side / control side | Parts still overlapping |
|---|---|---|---|
| 43 mm | All | 88 to 89 % / 90 % | 3 to 4 |
| 43 mm | Without 72 optional ones | 85 % / 86 % | 2 |
| 45 mm | All | 80 % / 81 to 82 % | 1 to 2 |
| 45 mm | Without 72 optional ones | 76 % / 79 % | 1 |
| 46 mm | All | 76 % / 78 % | 1 |

Optional: gate-source resistors R25 to R48, 0 ohm resistors R13 to R24, and the empty damper places R137 to R148 and C130 to C141.

**Limits.** This is a fit test, not a placement. It has no tracks or vias, and the 1.5 mm is an estimate. The last one or two overlaps are what a person would clear by hand. One or two random starts per row.

**It corrects `../sizing-25A`**, which counted 1951 mm2 of parts and found 82 mm2 to spare. The finished schematic has about 2450 mm2 on the same basis.

## Second test, with the real power stages
`skeleton.py` fixes what current and heat decide: two half bridges at the outer edges and one inside per motor, repeated by 90 degree turns, edge capacitors, motor pads, and the areas where vias carry current through the board (ground, VM, inner phase). `pack_skeleton.cpp` fits the rest around them in 30 seconds. Ground vias may lie inside a processor's own ground pad, VM vias anywhere inside the transistor's pad.

| Board | Parts | Fill, transistor side / control side | Clashes left |
|---|---|---|---|
| 43 mm | All | 90 % / 87 % | 19, 28 mm2, both battery pads and both plugs among them |
| 43 mm | Without 72 optional ones | 86 % / 83 % | 10, 15 mm2 |
| 45 mm | All | 80 % / 79 % | 8, 12 mm2, mostly processors touching a via area |
| 46 mm | All | 78 % / 74 % | 9, 7 mm2 |

**43 mm does not hold with all parts.** 45 mm looks workable but stays tight: signal tracks are still not counted. Picture: `skeleton-45mm.png`. One random start per row, via areas estimated.

## Result at 45 x 45 mm
With the inner half bridge turned by 90 degrees, each processor sits over a field of ground vias and each shunt in a corner outside the heatsink. After that all 426 parts found a place. KiCad's check: 0 courtyard overlaps, 0 differences from the schematic, 0 errors. All 244 distance limits in `.pcba-workflow/routing-constraints.json` are met. `tools/placement.json` holds the places and `tools/place_board.py` builds the board from them. This is a first placement: nothing is routed, and no reviewer has seen it.

Second pass of the packer: `pack_skeleton INPUT SIZE SEED MILLION_MOVES OUTPUT START_FILE START_TEMPERATURE`.

Run: `dump.py` with KiCad's Python, then `prep.py all`, `pack INPUT SIZE SEED MILLION_MOVES OUTPUT`, `draw.py`. The paths in them are those of the machine it ran on.

## After the first placement review: 47 x 47 mm
The review of the 45 mm placement (2026-12-31) was blocked. The rules it asked for were added to the packer by `review_rules.py`: ceramics away from edges, screws and the break line, free space around the battery pads, amplifiers and oscillators on the control side, and oscillators away from switching copper.

| Board | Heatsink side / control side filled | Real conflicts left after two passes |
|---|---|---|
| 45 x 45 mm | 84 % / 81 % | 6 to 9, two seeds |
| 47 x 47 mm | 77 % / 73 % | 1 (0.2 mm over a via area that can shift), three seeds |
| 49 x 49 mm | 71 % / 66 % | first pass only, already near zero |

**Third transistor of each motor.** It sits behind the screw, about 10 to 14 mm from its motor pad, so its current cannot leave on the top layer alone (4.4 mohm). Two inner layers would give the lowest resistance (`phase_c_path.py`, 0.4 to 0.6 mohm), but strips cut into the battery layer L3 raise that layer's loss from 3.6 to 8 W at 100 A. `copper_plan.py` solves all layers together:

| Copper, 2 oz, 100 °C | Layer | Result |
|---|---|---|
| Battery, 100 A | L3, whole | 4.4 W, 56 to 63 mV to the shunts |
| Motor supply after each shunt (VM), 25 A each | L4, one area per motor | 1.9 W for all four |
| Phase C | L4 strip, 3.3 mm wide | 1.49 mohm, 0.9 W while it carries 25 A |

The screw washer blocks only the outer layers; inner copper keeps 0.4 mm from the hole. The top layer beside the screw is full of gate resistors, so it is not counted. Small signal vias are not counted either: the heat calculation adds 10 % for them. Picture: `copper-plan-47mm.png`. What it means for the heat: `../sizing-25A/README.md`.

**Vias between layers.** The second review (2026-12-31) found no room for the vias that take 25 A from each shunt down to L4. The packer now keeps these areas free, at 0.6 mm pitch with filled and capped 0.3 mm vias:

| Where, per motor | Area | Vias, current in each at 25 A |
|---|---|---|
| Shunt to motor supply | 2.5 x 4.2 mm in and beside the shunt's motor pad | about 28, 0.9 A |
| Battery layer to shunt | 2.5 x 3.4 mm in the shunt's battery pad | about 20, 1.3 A |
| Phase C to its motor pad | 2.2 x 3.0 mm in the pad (motor 1: 2.2 x 2.2 mm) | about 15 (motor 1: 12), 1.7 to 2.1 A |
| Battery minus | four rows in the pad, 100 A | about 40, 2.5 A, the rest over the bottom layer |

The battery's minus pad moved 2 mm for this, so there are 3.8 mm between plus and minus.

**Result.** `placement-47mm.txt`, built by `tools/place_board.py`: 0 clashes, all 244 distance limits met (motor 1's amplifier limit went from 10 to 11 mm). `measure.py` prints the distances the reviews asked about. Still long: gate runs up to 22 mm, so those tracks must be 0.5 mm wide with their return beside or below them (`../motor-sim/README.md`).

**After the final review (2027-01-02).** C43 stands directly on a motor supply and was 1.35 mm from the bottom edge, across it. It now lies along the edge, 2.9 mm away, and D13 moved below it. The reviewer's own position would have covered the area kept free for the shunt's vias. C27 (5.4 mm) and C35 (4.4 mm) stay farther from their driver than the other bootstrap capacitors. The reviewer sees a possible place for C35 on the top side at (-20.2, 7.1); try it while routing motor 4. They only recharge the high gate, so the cost is a little more inductance.

**Vias in solder pads.** JLCPCB fills and caps vias by default and at no extra cost on boards with 6 or more layers, for holes of 0.15 to 0.55 mm ([capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), [via covering](https://jlcpcb.com/help/article/pcb-via-covering), read 2027-01-02). Its rule for vias is a pad 0.1 mm larger than the hole, 0.15 mm preferred, which our 0.45 mm pad on a 0.3 mm hole meets. With 2 oz copper, tracks and gaps must be at least 0.15 mm. The 0.254 mm ring in the same table is for component holes; confirm on the order form that it does not apply to vias.

**Gate runs against the simulated limit (2027-01-02).** The limit is 6 nH, about 22 mm of 0.5 mm wide track (estimate). Measured along x and y from driver to transistor, three runs are longer: 23.6 mm (motor 1, low gate of phase C, about 6.4 nH), 22.4 mm (motor 2) and 22.3 mm (motor 3), both high gate of phase B. Shorten or widen them in the trial routing, then repeat the simulation with the routed values.
