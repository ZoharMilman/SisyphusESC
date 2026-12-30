# Can the board hold 45 A on every motor?

**Replaced in part on 2026-12-30:** this was sized for 45 A continuous. The goal is now 25 A with 45 A bursts, see [the new sizing](../sizing-25A/README.md).

Status: proposal for the architecture gate, 2026-12-29. Everything is calculated or estimated, nothing is measured. Repeat it with `python heat_path.py` (about 40 seconds).

All currents are **motor-wire current, per motor, with all four motors loaded**. "Expected" uses middle estimates. "Favourable" and "unfavourable" move all estimates the same way at once, so the truth should lie between them.

## Answer

| Cooling | Continuous, unfavourable / **expected** / favourable | Your target | Holds? |
|---|---|---|---|
| Heatsink 40 x 40 x 18 mm, also touching board copper, 10 m/s, 30 °C air | 39 / **50** / 65 A | 45 A | **Yes as expected, not proven** |
| The same in 40 °C air | 35 / **45** / 59 A | 45 A | Just, no margin |
| The same with 5 m/s of air | 33 / **43** / 57 A | 45 A | No |
| Bare board, 10 m/s, 30 °C air | 11 / **16** / 27 A | 25 A | **No** |
| Bare board, 5 m/s | 8 / **12** / 22 A | - | - |

The rows are calculated with a 0.5 mm pad. The 1.0 mm pad chosen below costs about 1 A.

I recommend these numbers instead of the present ones:
- **Bare board: 15 A continuous, and 30 A for 10 s starting with the board at 60 °C or cooler.** Both at 10 m/s and 30 °C.
- **With heatsink: 45 A continuous**, with the conditions of the first row written beside it.
- **Heatsink peak: 55 A for 10 s slightly misses the limits** after steady 45 A (junction 104 °C, board 102 °C). Keep it as a goal to test.

"10 m/s" means air at the board, not flying speed. In the middle of a frame it can be much less. This is the biggest unknown.

**At 45 x 45 mm** (size chosen 2026-12-29), 10 m/s, 30 °C air, 1.0 mm pad, almost nothing changes: 39 / **49** / 64 A with heatsink and 12 / **17** / 29 A bare. Bare for 10 s from 60 °C: 28 / **33** / 45 A. The 55 A peak still misses by about 3 °C as expected.

## Which limits I used
- **Transistor:** 125 °C inside. TI recommends this as the operating maximum. 150 °C is the point of damage.
- **Board: 100 °C.** This is the stricter one. The processors are listed for 85 °C surroundings and, in this version, 105 °C inside. They sit on the same hot board, and the 125 °C version has no stock.

The board limit is a choice: it already uses the processors slightly outside their listed surroundings.

## The heatsink
| Item | Choice | Why |
|---|---|---|
| Size | 40 x 40 mm, 18 mm high in total, pin fins | 12 mm fails at 10 m/s (board 103 °C). 15 mm passes with 4 °C to spare, 18 mm with 11 °C |
| Transistor pad | 1.0 mm soft pad, about 7.5 W/mK, insulating | A 0.5 mm pad is only 1 °C better and forgives less if the board is bent |
| Second contact | About 4 cm2 of ground copper touches it through a thicker pad | Cools the board by 23 °C. Without it the rating falls to 41 A |
| Clamp | Four M3 screws at the 25.5 mm holes, with **solid stops** | The stop sets the pad thickness. Without stops the screws would crush the pad or bend the board |
| Air | 10 m/s through the fins | At 5 m/s even 18 mm is too little |

- **The 18 mm sink is based on a catalogue part** (Wakefield 910 series), with 25 % added for real mounting. That part has a clip for chips. Ours needs holes and stops, so it is a custom or modified part. Weight about 20 g (estimate).
- **Do not use the insulating sheet that TI's datasheet names.** Its 1.07 °C/W is per square inch. On our small packages it becomes about 36 °C/W each, and 45 A fails.
- **The heatsink itself gets to about 70 °C.** That can burn skin.
- **It must face the airflow.** Close to a closed frame plate it does little.

## How long does 45 A last without a heatsink?

| Board temperature at the start | Unfavourable | **Expected** | Favourable |
|---|---|---|---|
| 30 °C | 7 s | **9 s** | 16 s |
| 45 °C | 5 s | **7 s** | 13 s |
| 60 °C | 3 s | **5 s** | 9 s |
| 75 °C | 2 s | **2 s** | 5 s |

So "45 A for 10 s" does not hold. The small board stores only about 9 J per degree and gets about 60 W.

## Which part is hottest?
At 45 A the whole board makes about 58 W with the heatsink (expected case, 48 kHz):

| Source | W | Comment |
|---|---|---|
| 12 double transistors | 43 | About 3.6 W each |
| Battery and ground planes | 6 | At 2 oz inner copper |
| Copper from transistors to motor pads | 4 | Estimate, depends on layout |
| Battery pads, where the current squeezes in | 2 | 5 to 25 W if poured badly |
| Four current resistors | 1.6 | Rated 6 W each in the listing. Not the limit |
| Drivers and processors | about 2 | |

- **Bare board:** the transistors are hottest (97 °C at 15 A), but the board around them is only 2 °C cooler. The board limit stops us first.
- **Heatsink on the transistors only:** the hottest place moves to the **board near the battery pads** (112 °C). The transistors are at 103 °C. This is why the second contact matters.
- **Heatsink on both:** all within a few degrees, about 90 °C.

## How thick must the inner copper be?
With the heatsink at 45 A:

| Inner copper | Planes and battery pads | Hottest board spot | Heatsink rating | Bare rating |
|---|---|---|---|---|
| 0.5 oz | 28 W | 125 °C | 39 A | 13 A |
| 1 oz | 14 W | 100 °C | 45 A, no margin | 15 A |
| **2 oz** | **8 W** | **89 °C** | **50 A** | **16 A** |

**Order 2 oz inside. Accept 1 oz only for first tests, not for the 45 A promise. 0.5 oz is out.** If the fab refuses 2 oz, 8 layers with six 1 oz inner layers hold the same amount of copper.

Whatever the thickness, the battery pads need wide copper on both outer layers. Without it, 1 oz loses 11 W at the pads instead of 2.5 W and the board reaches 129 °C.

Thicker copper hardly helps the bare board: there the air is the bottleneck.

## What would make it better?
- **Slower switching.** 24 kHz instead of 48 kHz removes 14 W at 45 A and raises the bare rating from 16 to 21 A. It must be tested whether the motor still runs well at top speed.
- **Full throttle is easier than 90 %.** At full throttle nothing switches and the bare board could hold 28 A. A long climb at slightly less throttle is the hard case.
- **Two stacked 36 x 36 mm boards** make bare cooling worse: about 13 A, and only if air reaches both faces of the power board.

## Why trust this at all?
TI published tests of similar power stages, which I used as a check:
- For one TI board my air formula gives 37 W/m2K. Its results mean 20 to 54, depending on how much of the measured loss was really in the board. So the formula is plausible, but the uncertainty is a factor of 2 or more.
- **Evidence against us:** that TI board lost 10 W at 25 A battery current, about three times what its transistors alone explain. Connectors and copper may cost us more than estimated as well.
- TI ran six of our transistor packages on a larger board (65 x 60 mm): 33 A bare and 42 A with a heatsink for one motor, both below 90 °C. We ask for four times 45 A with twelve packages.

## What the first boards must measure
Use a fused supply, as for all bench tests.
1. **Heat path:** pass a known direct current through one stage. Compare watts and temperature with this calculation.
2. **Air speed** at the bare board and at the fins, on your real frame.
3. **Bare rating:** 10, 15, 20, 25 A on all motors until the temperature is steady. Stop at 100 °C on the board or 110 °C at the transistors.
4. **45 A bare from 45 and 60 °C:** time to 100 °C on the board.
5. **Heatsink rating:** 25, 35, 45 A for at least 5 minutes, then 55 A for 10 s. A 5 Ah battery is empty after 100 s at 180 A, so this needs a bench supply or battery bank.
6. **Pad contact:** check the print on the pad after removal, all 12 places, and board bending.
7. **Voltage drop** from battery pads to each motor stage at 180 A.
8. **Sensor error:** the difference between each temperature sensor and the hottest transistor.

## Warning about the temperature limit in AM32
As soon as the limit is passed, the firmware cuts the maximum throttle to roughly a quarter. That is not gentle: the drone would drop. Set the limit above every normal temperature and give the pilot an earlier warning by telemetry.

## Questions for you
1. Change the bare-board requirement to 15 A continuous and 30 A for 10 s? Recommended.
2. Is an 18 mm heatsink acceptable in height and weight, with air reaching the fins?
3. May the 45 A rating state its conditions: 10 m/s at the fins, 30 °C air?
4. Order 2 oz inner copper?

## Sources
Read on 2026-12-29 through a page-reading tool. Curves and drawings could not be read.
- [CSD88584Q5DC](https://ti.com/lit/gpn/CSD88584Q5DC), sections 4.1 to 4.4 and 6.1.2: 125 and 150 °C, 2.1 K/W to the top, 1.1 K/W to the VIN pad, height 1.05 mm
- [TI TIDA-01485 guide](https://ti.com/lit/pdf/tidude5), tables 8 and 9, and [TIDUCL0](https://ti.com/lit/pdf/tiducl0): measured power stages. The air temperature is not given, I assumed 25 °C
- [Wakefield 905/910 heatsinks](https://cdn11.bigcommerce.com/s-5cxhelh0x6/content/data_sheets/PIN%20FIN%20HEAT%20SINK.pdf): 40 mm, 18 mm high class (17.6 mm), 0.98 °C/W at 600 ft/min (3 m/s). The 40 mm rows are not clearly labelled in the text I got; the 12 mm value is confirmed by [the maker's part page](https://wakefieldthermal.com/wakefield-thermal-heatsink-40x40x12mm-pin-910-40-2-12-2-b-0/). Values above 3 m/s are my extrapolation
- [Gap Pad HC 5.0](https://www.farnell.com/datasheets/4788149.pdf), [Laird Tflex HD90000](https://www.farnell.com/datasheets/3190616.pdf), [Sil-Pad 980, now TSP 1680](https://datasheets.tdx.henkel.com/BERGQUIST-SIL-PAD-TSP-1680-en_GL.pdf): pads
- [STM32G431 datasheet copy](https://manualmachine.com/stmicroelectronics/stm32g431cbu6/24868336-datasheet), description: 85 °C surroundings, 105 °C inside. JLCPCB lists our part at 85 °C
- [JLCPCB capabilities](https://jlcpcb.com/capabilities/Capabilities): 0.5, 1 and 2 oz inner copper
- AM32 commit c2e7fd7, `Src/main.c`, lines 743 and 2412
- Losses: [motor-stage](../motor-stage/README.md), [noise](../noise/README.md)

## Words used here
- **Junction:** the silicon inside the transistor.
- **K/W:** degrees of heating per watt. Lower is better.
- **oz:** copper thickness. 1 oz is about 0.035 mm, a little less on finished inner layers.
- **Plane:** a copper layer that covers nearly the whole board.
