# Is 45 A continuous on all four motors realistic at 36 x 36 mm?

Status: design direction chosen by the owner on 2026-12-29, numbers are a first estimate. No parts are chosen, so every input is an assumption. Run `python heat.py` to repeat it.

## Answer
A bare board probably can't do it. 45 A on all four needs a heatsink and strong airflow, low-resistance transistors and careful copper.

```
good: 5.4 W per motor, 22 W for four at 45 A, needs 3.2 K/W to air
  bare board, 5 m/s air: 26 A on all four
  bare board, 10 m/s air: 32 A on all four
  bare board, 15 m/s air: 36 A on all four
middle: 8.0 W per motor, 32 W for four at 45 A, needs 2.2 K/W to air
  bare board, 5 m/s air: 21 A on all four
  bare board, 10 m/s air: 25 A on all four
  bare board, 15 m/s air: 28 A on all four
poor: 14.5 W per motor, 58 W for four at 45 A, needs 1.2 K/W to air
  bare board, 5 m/s air: 13 A on all four
  bare board, 10 m/s air: 16 A on all four
  bare board, 15 m/s air: 19 A on all four
5 Ah battery at 180 A lasts 100 s
```

## Why
- **Heat grows with current squared.** Going from 25 A to 45 A gives about 3 times the resistive heat.
- **A small board has little surface.** Both faces together are 26 cm2, which is all the air can cool.
- **Lower resistance helps directly.** In six-step drive the motor current always passes through two transistors in series.

## What the estimate leaves out
Real airflow is turbulent, which helps. Connectors, motor wires and hot spots are ignored. Heat from transistor body diodes and gate drive is ignored, which makes the estimate slightly optimistic.

## Comparison
The [MicoAir743V2 AIO manual](https://micoair.com/en/docs/flight-controller/micoair743-aio-series/micoair743v2-aio-45a-manual) (read 2026-12-29) claims 45 A continuous on four channels at 36 x 36 x 8 mm and 10 g. It says the rating depends on propeller airflow, ambient temperature and cooling, and gives no numbers for them, so it can't be compared directly. Ours will state its test conditions.

## Decision
Design for both uses with a removable heatsink. It keeps the thin, light board for normal flight and still allows 45 A continuous.
- **Bare:** about 25 A continuous on all four, 45 A for about 10 s.
- **Heatsink and strong airflow:** 45 A continuous on all four.

The cost is layout freedom: the heatsink side must stay flat and clear.

## Options considered
1. 45 A on all four, with a heatsink and stated airflow.
2. 45 A on all four for a short time, and a lower continuous figure, without a heatsink.
3. A larger board with more copper and surface.

## How it will be settled
Repeat with real part data when parts are selected, then measure board temperature under load on the first prototypes.
