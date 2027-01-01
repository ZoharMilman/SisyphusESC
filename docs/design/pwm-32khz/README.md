# Does AM32 still run well at a fixed 32 kHz?

2027-01-02, simulated, nothing measured. Yes. The setting was chosen for heat (D-0028), but it leaves fewer switching periods per motor step, so we ran the real AM32 code again with the circuit model of `../motor-sim`.

| Case | Setting | rpm | Motor A (RMS) | Peak A | Heat W | Lost sync |
|---|---|---|---|---|---|---|
| Cruise, 62 % | follows speed | 9323 | 29.0 | 46 | 7.5 | 0 |
| | **32 kHz** | 9326 | 29.1 | 47 | 7.2 | 0 |
| Burst from cruise, four motors | follows speed | 9109 | 27.5 | 72 | 6.8 | 0 |
| | **32 kHz** | 9117 | 27.6 | 72 | 6.6 | 0 |
| Fast motor, 85 % | follows speed | 18035 | 36.5 | 53 | 12.7 | 0 |
| | **32 kHz** | 18216 | 37.2 | 55 | 11.3 | 0 |
| Small racing motor, 85 % | follows speed | 23730 | 33.9 | 48 | 13.2 | 1 |
| | **32 kHz** | 24114 | 34.9 | 50 | 11.1 | 1 |

- At full throttle both settings give the same result, because nothing switches then. An empty 4S battery behaves the same too, including two lost steps.
- The rows show the end of each run; for the burst that is after it has returned to 62 %. During the burst the lowest bridge supply was 16.3 V against 16.9 V before.
- The small motor loses one step with either setting, so 32 kHz is not the cause.
- **Limits:** motor data is assumed, nothing here includes layout, and motors faster than 24000 rpm at part throttle were not run.

Run it: build the work directory as `../motor-sim/README.md` describes, then `python run.py WORK OUT [case ...]`. It runs two cases at a time; four overload a 4-core computer.
