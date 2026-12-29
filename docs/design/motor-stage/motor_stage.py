"""First-pass sizing of one motor stage: losses, board area, bus, short circuit.

Run: python motor_stage.py
Part values are read from the datasheets named in README.md. Lines marked
"estimate" are not from a datasheet. Results are for choosing parts, not ratings.
"""
from math import sqrt

V = 25.2            # full 6S battery
SHUNT = 0.2e-3      # ohm
COPPER = 0.5e-3     # ohm per motor, battery pad to motor pad and back: estimate
HOT = 1.45          # RDS(on) at about 125 C over 25 C: estimate
T_DEAD = 500e-9     # AM32 DEAD_TIME 80 at 160 MHz
I_GATE = 0.5        # A, average during the edge, STDRIVE101 class: estimate
VG = 11.0           # V, gate supply: estimate for a 12 V regulator near dropout
T_MIN = 20e-9       # s, fastest edge we allow: choice

# name: RDS max at 10 V (mohm), QG, QGD, QGS, QRR (nC), VSD (V), packages per motor
FETS = {
    "CSD88584Q5DC  40 V half bridge": (0.95, 137, 26, 24, 34, 0.75, 3),
    "BSC007N04LS6  40 V 5x6":         (0.70, 94, 11.2, 17, 133, 0.78, 6),
    "ISC010N04NM6  40 V 5x6":         (1.00, 67, 9, 16, 152, 0.80, 6),
    "BSZ018N04LS6  40 V 3.3x3.3":     (1.80, 31, 3.8, 5.6, 55, 0.78, 6),
    "BSC012N06NS   60 V 5x6":         (1.20, 115, 21, 35, 170, 0.80, 6),
    "CSD88599Q5DC  60 V half bridge": (2.10, 43, 7.0, 10.1, 172, 0.80, 3),
}


def loss(fet, i, f):
    """Worst case for one motor: full battery, phase current i, one leg switching."""
    r, qg, qgd, qgs, qrr, vsd, _ = fet
    edge = max(T_MIN, (qgd + qgs / 2) * 1e-9 / I_GATE)
    cond = 2 * i * i * r * 1e-3 * HOT          # always two transistors in series
    sw = 0.5 * V * i * 2 * edge * f
    dead = 2 * T_DEAD * f * i * vsd
    rec = qrr * 1e-9 * V * f
    fets = cond + sw + dead + rec
    gate = 2 * qg * 1e-9 * V * f               # linear 12 V regulator: charge x battery
    return dict(edge=edge * 1e9, cond=cond, sw=sw, dead=dead, rec=rec, fets=fets,
                gate=gate, shunt=i * i * SHUNT, copper=i * i * COPPER,
                total=fets + gate + i * i * (SHUNT + COPPER))


def losses():
    print("LOSS PER MOTOR, W, hot, 25.2 V, phase current")
    for f in (24e3, 48e3):
        print(f"\nPWM {f/1e3:.0f} kHz")
        print(f"{'':32s}{'A':>4s}{'edge ns':>8s}{'cond':>6s}{'switch':>7s}{'dead':>6s}"
              f"{'recov':>6s}{'FETs':>6s}{'driver':>7s}{'shunt':>6s}{'copper':>7s}"
              f"{'total':>6s}{'x4':>6s}{'W/pkg':>6s}")
        for name, fet in FETS.items():
            for i in (25, 45, 55):
                p = loss(fet, i, f)
                print(f"{name:32s}{i:4d}{p['edge']:8.0f}{p['cond']:6.1f}{p['sw']:7.1f}"
                      f"{p['dead']:6.1f}{p['rec']:6.1f}{p['fets']:6.1f}{p['gate']:7.2f}"
                      f"{p['shunt']:6.2f}{p['copper']:7.1f}{p['total']:6.1f}"
                      f"{4*p['total']:6.0f}{p['fets']/fet[6]:6.2f}")
    # cross-check: TI states 3.5 W at 24 V, 35 A, 20 kHz, 125 C for one half bridge
    r, qg, qgd, qgs, qrr, vsd, _ = FETS["CSD88584Q5DC  40 V half bridge"]
    edge = (qgd + qgs / 2) * 1e-9 / I_GATE
    model = 35**2 * 0.68e-3 * HOT + 24 * 35 * edge * 20e3 + 2 * T_DEAD * 20e3 * 35 * vsd
    print(f"\nCheck against TI, one half bridge, 35 A: model {model:.1f} W, datasheet 3.5 W")


# Area of each part with 0.3 mm of space around body and pads, mm2
def pads(a, b, gap=0.6):
    return (a + gap) * (b + gap)


SMALL = pads(1.4, 0.6, 0.4)      # 0402 with pads
FET_AREA = {
    "24 x 5x6 mm":            24 * pads(6.15, 5.15),
    "24 x 3.3x3.3 mm":        24 * pads(3.7, 3.4),
    "12 x half bridge 5x6":   12 * pads(6.0, 5.0),
}
MCU = {"48-pin 7x7": 4 * pads(7.3, 7.3), "32-pin 5x5": 4 * pads(5.3, 5.3),
       "WLCSP49 3.3x3.1": 4 * pads(3.3, 3.1)}
DRV = {"STDRIVE101 4x4 + INA186": 4 * (pads(4.3, 4.3) + pads(2.4, 2.0)),
       "DRV8323H 6x6": 4 * pads(6.3, 6.3)}
REST = {
    "4 shunts 2512":                          4 * pads(6.9, 3.4),
    "24 ceramics 0603 at the half bridges":   24 * pads(2.4, 0.9, 0.4),
    "8 ceramics 1206 on the bus":             8 * pads(4.0, 1.8),
    "4 x 40 resistors and capacitors 0402":   160 * SMALL,
    "3.3 V supply (estimate)":                80,
    "CAN transceiver and clock (estimate)":   30,
    "signal and CAN connectors (estimate)":   80,
    "4 groups of SWD pads (estimate)":        20,
}
HOLES = 4 * 33       # 6.5 mm keep-out circle at each hole: estimate
WIRES = 12 * 13 + 80 # motor pads and battery pads, used on both sides: estimate
FILL = 0.70          # share of free area parts can take and still route: estimate


def free(side):
    """Free area of one board face, mm2: outline minus 0.5 mm rim, holes, wire pads."""
    return (side - 1) ** 2 - HOLES - WIRES


def area():
    print("\nAREA, mm2")
    print(f"one 36 x 36 face: {36*36} gross, {free(36):.0f} free after rim, holes, wire pads")
    for k, v in {**FET_AREA, **MCU, **DRV, **REST}.items():
        print(f"  {k:40s}{v:6.0f}")
    rest = sum(REST.values())
    print(f"\n{'transistors':24s}{'processor':18s}{'driver':26s}{'need':>6s}{'36x36':>7s}"
          f"{'40x40':>7s}{'42x42':>7s}{'44x44':>7s}  smallest square at 70 %")
    for a, m, d in [("24 x 5x6 mm", "48-pin 7x7", "STDRIVE101 4x4 + INA186"),
                    ("12 x half bridge 5x6", "48-pin 7x7", "DRV8323H 6x6"),
                    ("12 x half bridge 5x6", "48-pin 7x7", "STDRIVE101 4x4 + INA186"),
                    ("24 x 3.3x3.3 mm", "48-pin 7x7", "STDRIVE101 4x4 + INA186"),
                    ("12 x half bridge 5x6", "32-pin 5x5", "STDRIVE101 4x4 + INA186"),
                    ("12 x half bridge 5x6", "WLCSP49 3.3x3.1", "STDRIVE101 4x4 + INA186")]:
        need = FET_AREA[a] + MCU[m] + DRV[d] + rest
        s = 30.0
        while 2 * free(s) * FILL < need:
            s += 0.1
        print(f"{a:24s}{m:18s}{d:26s}{need:6.0f}"
              + "".join(f"{need/2/free(x):7.0%}" for x in (36, 40, 42, 44))
              + f"  {s:.1f} mm")
    top = FET_AREA["12 x half bridge 5x6"] + REST["24 ceramics 0603 at the half bridges"]
    bot = rest - REST["24 ceramics 0603 at the half bridges"] + MCU["48-pin 7x7"] \
        + DRV["STDRIVE101 4x4 + INA186"]
    print("\nChosen parts, side by side: heatsink side has transistors and their ceramics")
    for x in (36, 40, 42, 44):
        print(f"  {x} x {x}: heatsink side {top/free(x):.0%}, other side {bot/free(x):.0%}")
    # Update after the link, supply and heat designs
    low, high = bot + 204 - 40, bot + 204   # supply, CAN, clock, connectors: 414, not 210 mm2
    contact = 400                           # ground copper the heatsink must touch
    print(f"\nUpdate: other side needs {low:.0f} to {high:.0f} mm2, heatsink contact takes {contact} mm2")
    for x in (36, 42, 43, 44, 45, 46):
        spare = FILL * (free(x) - contact) - top   # room for low parts on the heatsink side
        room = FILL * free(x) + spare
        print(f"  {x} x {x}: room {room:5.0f} mm2, left over {room-high:5.0f} to {room-low:5.0f}")


def bus():
    print("\nBUS")
    print("Capacitor ripple, 45 A at half duty: one motor "
          f"{45*0.5:.1f} A RMS, four unsynchronised {45*0.5*2:.0f} A RMS")
    best = max((45 * d * d * sqrt(d * (1 - d)), d) for d in [x / 100 for x in range(1, 100)])
    print(f"With a propeller (current about duty squared, 45 A at full duty): worst {best[0]:.1f} A "
          f"at duty {best[1]:.2f}, four motors {2*best[0]:.0f} A RMS")
    for v in (40, 60):
        print(f"{v} V transistor: 80 % limit {0.8*v:.0f} V, {0.8*v-V:.1f} V above a full 6S battery")
    for l, i, vp in ((0.7e-6, 220, 32), (1.0e-6, 220, 32)):
        print(f"Lead energy, {l*1e6:.1f} uH and {i} A, peak {vp} V: {l*i*i/(vp-V)**2*1e6:.0f} uF, battery still connected, no resistance")
    print(f"100 A braking current into 20 mohm of battery and leads: +{100*0.02:.1f} V (estimate)")


def fault():
    print("\nSHORT CIRCUIT, driver watches drain-source voltage")
    r_cold, r_hot, r_sh = 0.68e-3, 0.95e-3 * HOT, SHUNT
    for name, lo, typ, hi, t in (("STDRIVE101 SCREF 0.20 V", .1, .2, .3, 6.45),
                                 ("STDRIVE101 SCREF 0.25 V (interpolated)", .1375, .25, .3625, 6.45),
                                 ("DRV8323H 0.13 V (no tolerance found)", .13, .13, .13, 4.0)):
        print(f"  {name:42s} trips at {lo/r_hot:4.0f} A (hot, lowest) to {hi/r_cold:4.0f} A (25 C, highest),"
              f" after at most {t} us")
    for l in (0.2e-6, 0.5e-6):
        rise = V / l * 1e-6
        print(f"  shorted motor wires, {l*1e6:.1f} uH: {rise:.0f} A/us, {rise*4.4:.0f} A more in 4.4 us typical,"
              f" {rise*6.45:.0f} A in 6.45 us (resistance ignored)")
    print(f"  bootstrap: 137 nC and 225 uA for 190 us from 1 uF: {137e-9/1e-6 + 225e-6*190e-6/1e-6:.2f} V droop")
    print(f"  gate supply load at 48 kHz: {2*137e-9*48e3*1e3:.0f} mA of 50 mA")


if __name__ == "__main__":
    losses()
    area()
    bus()
    fault()
