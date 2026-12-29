"""First heat estimate for a 4-in-1 ESC. Every input below is an assumption until parts are chosen.
Loss per motor: two transistors and board copper carry I (six-step drive), plus switching loss.
Cooling: laminar flat plate, h = 0.664 k/L Re^0.5 Pr^(1/3), both board faces, uniform temperature.
"""
import math

V, SIDE, RISE, HOT = 25.2, 0.036, 70.0, 1.4      # V, m, K above air (30 to 100 C), Rds(on) factor when hot
CASES = {                                        # Rds(on) cold, copper ohm, V*I overlap s per PWM period, PWM Hz
    "good":   (0.7e-3, 0.3e-3, 30e-9, 24e3),
    "middle": (1.0e-3, 0.5e-3, 50e-9, 24e3),
    "poor":   (1.5e-3, 0.8e-3, 80e-9, 48e3),
}


def loss(i, rds, rcu, t, f):
    return i * i * (2 * rds * HOT + rcu) + V * i * t * f


def plate_h(v, k=0.028, nu=1.9e-5, pr=0.7):
    return 0.664 * k / SIDE * math.sqrt(v * SIDE / nu) * pr ** (1 / 3)


for name, c in CASES.items():
    four = 4 * loss(45, *c)
    print(f"{name}: {four / 4:.1f} W per motor, {four:.0f} W for four at 45 A, needs {RISE / four:.1f} K/W to air")
    for v in (5, 10, 15):
        room = plate_h(v) * 2 * SIDE ** 2 * RISE / 4
        r, s = 2 * c[0] * HOT + c[1], V * c[2] * c[3]
        print(f"  bare board, {v} m/s air: {(-s + math.sqrt(s * s + 4 * r * room)) / (2 * r):.0f} A on all four")
print("5 Ah battery at 180 A lasts", round(5 * 3600 / 180), "s")
