# How the battery and the six capacitors connect
![Battery end](battery-end.png)

**No extra holes on the main board.** Each of the two 6 x 6 mm battery pads takes two wires side by side:

| Wire | Conductor | Why |
|---|---|---|
| Battery lead, 10 AWG silicone | about 3.0 mm wide tinned | 100 A continuous, 180 A for 5 s |
| Link to the capacitors, 14 AWG, about 10 mm long | about 1.9 mm wide tinned | Carries only the ripple current, about 23 A |

Together 4.9 mm on a 6 mm pad. There are 3.8 mm between plus and minus.

**The capacitors sit off the board** on two flat copper bars, 3 x 1 mm or more, one above the other with insulation between them. The cans lie flat, three on top and three underneath, legs 10 mm or less, about 22 mm high in total. The bars can also be a small two-layer board later. Insulate all of it with heat shrink.

**Inductance.** Two 10 mm links 6 to 10 mm apart are about 8 nH, the board adds about 3 nH: 11 nH, limit 15 nH (LB-5 in `.pcba-workflow/layout-budget.json`, from the simulation). Formula, not measured. So keep the links short and press them together after the pads.

**Strain relief.** The pads are not made to hold cable pulls: a cable tie holds both leads to the frame within about 30 mm. There is no on-board fuse, so check plus to minus with an ohmmeter before every first connection.

**Open.** Heat of the joints at 100 A and the temperature of the cans are to be measured on the prototype. Wire sizes are common practice, not calculated for this installation.
