# Hazards and protection (SF1)

Gate G1, 2026-12-29, updated 2026-12-30 for 25 A continuous and 45 A bursts. Voltage: battery up to 25.2 V, design limit 32 V at the transistors. No mains. The main dangers are stored energy, very high current, heat and propellers, not electric shock. Nothing is measured yet. Details: `power-design.md`, `motor-drive.md`, `thermal.md`, `wired.md`.

| ID | Hazard | Protection | What remains | Proof |
|---|---|---|---|---|
| H-01 | A motor starts unexpectedly and the propeller injures someone | Outputs off at power-up, reset and flashing (SAFE-1). Arming needs about 1 s of zero throttle | Firmware error | Bench without propellers. All work on the bench without propellers |
| H-02 | Signal lost in flight | Last command for 0.5 s, then off (SAFE-2) | The drone falls | Pull the signal on the bench |
| H-03 | Battery connected the wrong way round | Connector cannot be mated reversed (SAFE-3) | Wires soldered wrongly: board destroyed, fire possible. No electronic protection | Check polarity with a meter before the first plug-in |
| H-04 | Short in the battery path or two failed transistors in one leg | None on the board (SAFE-4, owner decision). Fused supply on the bench | In flight: fire possible, all motors stop | Fused first power-up |
| H-05 | Short in one motor stage | Driver switches off by itself within 7 us of passing its trip level, 0.37 V across a transistor (SAFE-6). Simulated: 10 us after a typical short, 41 us with cold, slow parts | Survival of the other transistors is not proven | Provoked short, fused, stage by stage |
| H-06 | Overload of a motor | AM32 current limit, must be switched on (SAFE-7) | Slow, 50 ms or more. It acts on battery current, so at half throttle the motor wires can carry twice the set value | Read the setting back, stall test, measure wire current at half throttle |
| H-07 | Overheating | Temperature reading per motor and AM32 limit. The limit cuts throttle hard, so an earlier warning is needed | Drone drops when the limit acts | Heat tests, 100 C board limit |
| H-08 | Heatsink or board burns skin | Marking and instructions. Heatsink and board can be far above 60 C, board up to 100 C | Touching right after a run | Temperature measurement |
| H-09 | Voltage spike at plug-in | Capacitor bank always fitted, plug with pre-charge resistor | Without the bank the ceramics can reach 41 to 47 V | Scope at plug-in, limit 32 V |
| H-10 | Voltage rises when motors brake | Gentle braking, bank, connector that stays closed. No clamp diode, it would act too late | Connector opens while braking | Scope at a full-speed stop and at a sudden throttle cut, limit 32 V |
| H-11 | Capacitor bank overheats | Six cans, 3.6 to 3.9 A each at steady 25 A, 4.1 A at the worst throttle in a burst, rated 3.8 A at 105 C | 25 A at half duty on a test stand is not covered | Can temperature, limit 105 C |
| H-12 | Heatsink touches live metal | Insulating pad and solid stops. Transistor tops count as live | Damaged pad | Resistance heatsink to battery and phases before each power-up |
| H-13 | Battery voltage on the flight controller plug | Fuse F1, 1 A, breaks 300 A at 32 V DC (Littelfuse 451/453 sheet, confirmed). Plan at most 0.75 A continuous at 25 C, less on a hot board (`est`). Its own 0.15 ohm keeps a hard short to about 120 A | Wrong pin order destroys the flight controller | Check the pin order with a meter |
| H-14 | Static discharge at plugs | D2 to D4, D17 and D18 on the debug plug, and the ratings of the CAN chips | SWD test pads, and all SWD lines after snapping, have only 100 ohm | Visual and function test |
| H-15 | Power fed back through signal wires | 100 ohm in series, no 5 V, debug 3.3 V only as level sense behind 220 ohm | A clone programmer that supplies 3.3 V | Voltage on 3.3 V with only one side powered, limit 0.3 V |
| H-16 | The shared 3.3 V supply fails | None. All motors stop | The drone falls, as with any one motor lost | Supply tests |
| H-17 | PC connected while motors run | Laptop on battery or USB isolator | Ground current through the PC | Instruction |
| H-18 | Battery plug or wires overheat | None on the board. The AS150U plug is listed at 70 A continuous, 140 A peak, against 100 A and 180 A at full load | Plug or solder melts, fire possible | Choose plug and wire for the measured current. Plug temperature in every load test |
| H-19 | The regulator fails shorted and puts battery voltage on 3.3 V | None. The rail is shared by all four motors | All processors destroyed, motors stop, debugger at risk | Current-limited first power-up without a PC connected |
| H-20 | Battery discharged too far | AM32 low-voltage cut-off is off, because it would stop motors in flight. The flight controller or pilot must watch the voltage | Damaged battery, fire risk on the next charge | Voltage alarm set before the first flight |

Open for the owner: H-04 was decided at the requirements. H-10 (no clamp diode) and H-16 (one supply) are part of the power tree approval.
