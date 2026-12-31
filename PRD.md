# Sisyphus - Rev A0
<!-- Generated from requirements.json -->

## Goal and scope
A 4-in-1 brushless motor controller for a quadcopter: one board that drives four three-phase motors from one battery of 4 to 6 cells in series (4S to 6S). It is heavily inspired by the motor controller part of the MicoAir743V2 AIO. First run is prototypes. Out of scope: flight controller, motors, propellers, battery, enclosure.

## Operating behavior
At power-up all motor outputs stay off until valid commands arrive. Each motor starts, runs and stops on its own command. If commands stop, or a motor's current or the board temperature passes its limit, the affected outputs are reduced or switched off without disturbing the supply of the others. Limits and timing are open.

## Interfaces
Battery input. Four three-phase motor outputs. DShot throttle input per motor (main). CAN bus (option, fitted on the board). One locking connector for programming and debugging all four STM32s.

## Requirements

| ID | Requirement | Target |
|---|---|---|
| PWR-1 | Runs from a 4S, 5S or 6S lithium battery [brief:owner 2026-12-29, 4-6S] | All functions work from 12.0 V to 25.2 V at the battery input, with no change to the board between batteries SPEC |
| PWR-2 | Continuous current per motor, heatsink fitted [brief:owner 2026-12-30, 25 A continuous and 45 A in short bursts] | 25 A average continuous in the motor wires on all four motors at once, heatsink fitted, 5 m/s air at the heatsink fins, air at 30 C, board at most 100 C. To be confirmed by tests SPEC |
| PWR-3 | Battery current with all four motors loaded, heatsink fitted [estimate:four times PWR-2 and PWR-7, worst case] | 100 A average, 180 A peak for 5 s ASSUMPTION |
| PWR-4 | Battery voltage and current are measured [brief:sisyphus_HLD.drawio sensing blocks] | Both readings are available to the firmware, accuracy open SPEC |
| PWR-5 | Logic supply is made on the board [allocation:3.3 V from HLD, tolerance chosen] | 3.3 V +/-5% over the whole PWR-1 range with all motors switching TARGET |
| PWR-6 | Current per motor, bare board [estimate:docs/design/heat-path, not measured] | 15 A average continuous in the motor wires on all four motors at once, 30 A peak for 10 s starting with the board at 60 C or cooler, in 10 m/s air at 30 C, board at most 100 C ASSUMPTION |
| PWR-7 | Short peak current per motor, heatsink fitted [brief:owner 2026-12-30, 25 A continuous and 45 A in short bursts] | 25 A average, 45 A peak for 5 s starting from steady 25 A, conditions as PWR-2 SPEC |

| ID | Requirement | Target |
|---|---|---|
| IO-1 | Speed range [estimate:15000 rpm from brief, 14 poles assumed] | Each motor output holds closed-loop commutation at 15000 rpm with a 14-pole motor (1750 Hz electrical). Reaching that speed also needs a motor suited to the battery voltage. Motor is a placeholder until tests ASSUMPTION |
| IO-2 | CAN bus as a second way to command and read the controllers [brief:owner 2026-12-29, DShot main and CAN included] | All four motors accept commands and return readings over one CAN bus. The board also works with CAN unconnected SPEC |
| IO-3 | Firmware loading without USB on the board [brief:owner 2026-12-29, ST-Link instead of USB-C] | First load with an ST-Link on a PC over the IO-6 connector. Later updates over the same connector or through the flight controller. No USB-C connector SPEC |
| IO-4 | One STM32 per motor, running AM32 [brief:owner 2026-12-29, four chips] | Four STM32 processors, each driving one motor, each a type that has CAN and an AM32 version with CAN SPEC |
| IO-5 | DShot throttle input per motor [brief:owner 2026-12-29, DShot main and CAN included] | DShot300 and DShot600 accepted on four inputs, with speed returned on the same wire SPEC |
| IO-6 | Locking connector for programming and debugging [brief:owner 2026-12-29, must lock on] | An ST-Link reaches each of the four STM32s over SWD through a connector whose plug latches and does not come out when the cable is pulled lightly. Test pads alone are not enough SPEC |
| IO-7 | Debug connector sits on a section that can be snapped off [brief:owner 2026-12-29, tear-off suggested] | The board works the same before and after the section is removed. Small SWD pads for each STM32 stay on the main board. No battery voltage crosses the break line SPEC |

| ID | Requirement | Target |
|---|---|---|
| SAFE-1 | Outputs are off without a valid command [allocation:propeller hazard] | No motor turns during power-up, reset or flashing TARGET |
| SAFE-2 | Loss of command: ride through short dropouts, then stop [allocation:AM32 main.c signal timeout, stock behaviour] | A dropout shorter than 0.5 s keeps the last command. After 0.5 s without a valid command all outputs are off TARGET |
| SAFE-3 | Reversed battery connection is prevented [brief:commit 1ae93f1, asymmetrical connector] | The battery connector cannot be mated the wrong way round SPEC |
| SAFE-4 | Battery short protection is outside the board [brief:owner 2026-12-29, no fuse on the board] | No fuse on the board. Bench tests use a fuse in the battery lead. A leg with both transistors failed short is not disconnected in flight SPEC |
| SAFE-5 | Supply spikes stay inside part ratings [allocation:20% voltage margin] | Peak at the power transistors stays below 80% of their voltage rating at the PWR-7 peak current TARGET |
| SAFE-6 | Hardware stops a short circuit in one motor stage [allocation:AM32 current limit is slow software] | With an output shorted, or one transistor of a leg failed short, the stage switches off without firmware before the remaining transistors are damaged. The other three motors keep running. Time limit set from the transistor data at part selection TARGET |
| SAFE-7 | Per-motor current limit is switched on [allocation:AM32 main.c, limits.current] | Each controller is delivered with the AM32 current limit set. It is off when the setting is 0 TARGET |

| ID | Requirement | Target |
|---|---|---|
| MECH-1 | Mounting holes match the board that inspired it [brief:owner 2026-12-29, 25x25 like the MicoAir AIO] | Four holes on a 25.5 x 25.5 mm pattern SPEC |
| MECH-2 | Board outline [brief:owner 2026-12-30, one 47 x 47 mm board chosen on a decision card 2026-12-31, was 43 x 43 mm] | At most 47 x 47 mm after the debug section is snapped off, without heatsink and wires SPEC |
| MECH-3 | Removable heatsink [brief:owner 2026-12-29, removable heatsink] | A flat heatsink clamps onto the power transistors and can be removed. Its side stays flat and clear, and the board works without it SPEC |
