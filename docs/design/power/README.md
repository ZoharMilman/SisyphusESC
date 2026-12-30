# How does the board make its 3.3 V, and how does it survive the battery?

**Replaced in part on 2026-12-30:** this was sized for 45 A continuous. The goal is now 25 A with 45 A bursts, see [the new sizing](../sizing-25A/README.md).

Status: proposal, 2026-12-29. Calculations and estimates, nothing is measured. Full record with sources: [power-design.md](../../../.pcba-workflow/power-design.md).

## Answer
- **One small step-down regulator** makes 3.3 V straight from the battery for the whole board.
- **A diode and a capacitor in front of it** keep 3.3 V alive when a motor stage shorts and the battery voltage dips.
- **One big capacitor is not enough.** The battery input needs a bank of about **six**, or they overheat.
- **The battery plug should have a built-in pre-charge resistor** against the plug-in spark.

## How much 3.3 V do we need?

| Used by | Current |
|---|---|
| Four processors | 160 mA (estimate) |
| Four clock chips | 40 mA |
| Four CAN chips | 33 mA quiet, 60 mA busy |
| Rest | 3 mA |
| **Total** | **about 0.26 A, worst single fault 0.39 A** |

The regulator can deliver 0.6 A. The gate drivers make their own supply from the battery.

## Which regulator?
The battery gives at most 25.2 V, but a fault can push the board to 40 V or more for a moment. So we want a part that survives far more.

| Part | Survives | Block size | Price | Result |
|---|---|---|---|---|
| **TI LMR36506** | 70 V | 80 mm2 | 1.15 USD | **Chosen:** works properly over the whole range on guaranteed limits, stays cooler |
| TI LMR51606 | 70 V | 82 mm2 | 0.86 USD | Second. Easier to solder by hand, but one timing limit is only given as "typical" |
| TI TPSM365R6, coil built in | 70 V | 73 mm2 | 4.98 USD | Smallest. Worth it only if we fight for every mm2 |
| TI TPS560430 | 38 V | similar | not read | Out: not enough voltage |
| Diodes AP63203 | 35 V | not calculated | not read | Out: not enough voltage, 15 in stock |

A simple linear regulator lost at once: it would turn 5.7 W into heat.

JLCPCB has about 2500 pieces of the chosen part. DigiKey had none of the three 70 V parts that day, so we should reserve them early.

## What if one motor stage shorts?
The battery voltage can collapse for up to 7 millionths of a second, until the gate driver switches off. Without protection all four processors could restart, and the drone would fall.

The diode works like a check valve: current goes in, but not back out. Behind it, a 10 uF capacitor feeds the regulator for at least **117 millionths of a second**. That is 17 times longer than needed.

## One supply for four motors: is that wise?
If this supply fails, all four motors stop. We accept it, because a quadcopter falls when **any one** motor stops. Four supplies would mean four parts that can each bring it down, and 240 mm2 we do not have.

If 3.3 V drops too far, the processors reset, the driver inputs fall to "off" and the motors coast. After a reset AM32 wants about one second of zero throttle before it runs again, so **a motor that resets in flight stays off**.

## Why six big capacitors?
The motor stages take current in pulses. The capacitors deliver the pulses, and that heats them. With propellers, the worst point is near 83 % throttle: about 23 A of pulses for four motors. One capacitor is rated for 3.8 A.

| Capacitors, 470 uF 35 V | Heat in each | Result |
|---|---|---|
| 1 | 8.5 W | Destroyed |
| 2 | 2.3 W | Too hot |
| 4 | 0.6 W | Fine up to about 57 % throttle |
| **6** | 0.27 W | Proposed. 8 % over the rating at the very worst point |
| 8 | 0.15 W | Always inside the rating |

Each is 10 mm wide and 12.5 mm tall and costs about 0.30 USD. They do not fit on the board, so they sit on a small extra board right at the battery pads. Buying larger values does not help: the number of capacitors counts.

**A sudden throttle cut** needs them as well: the current in the battery wires pushes the voltage up. With six capacitors it peaks near 28 to 29 V, with only one at 32 to 34 V, above our 32 V limit.

## Plugging in the battery
- **Without the big capacitors:** the voltage can swing up to 41-47 V. That can destroy the 40 V transistors. Never power the board without them.
- **With them:** at most 28 V, but 600 to 1000 A for an instant. That is the spark that eats connectors.
- **With a pre-charge plug** (XT90-S or AS150U type): only about 5 A.

**The plug limits the current, too.** A shop lists AS150U at 70 A continuous and XT90-S at 45 A. Four motors at 45 A could draw up to 180 A. No plug we looked at carries that all the time.

## Why no clamp diode?
A clamp diode should eat voltage spikes. Our limit is 32 V. A diode that ignores a full battery only does real work at 39 to 45 V, which is too late. If it fails, it usually becomes a short across the battery. The capacitor bank and gentle braking protect better. We must measure the braking peak on the first board.

## Does it fit?
The supply needs 80 mm2 on the control side. Together with CAN, clocks and connectors this is about 414 mm2. The earlier space budget had only 210 mm2. **At 42 x 42 mm the control side would be about 95 % full, not 82 %.** This has to be solved before placement. With two stacked boards, the supply moves to the control board unchanged.

## Questions for you
1. **Regulator:** one LMR36506 for all four motors? Recommended.
2. **Capacitors:** six on a small extra board? Recommended. Four if you mostly fly below half throttle.
3. **Battery plug:** a type with pre-charge resistor, and accept that it limits the total current? Recommended.
4. **No clamp diode?** Recommended.

## Words used here
- **Step-down regulator:** turns a high voltage into a low one by fast switching, with little heat.
- **Ripple current:** the pulsing part of the current that flows in and out of the capacitors.
- **Pre-charge:** filling the capacitors slowly through a resistor before the real contact closes.
