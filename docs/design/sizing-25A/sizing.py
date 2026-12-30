"""Resizing for 25 A continuous and 45 A bursts. Run: python sizing.py (about 20 s)

Uses the heat model in ../heat-path. New here: a 36 x 36 mm heatsink that touches
only the transistors, 8 mm fins (extrapolated from the 12 to 18 mm catalogue values),
the time a 45 A burst may last after steady 25 A, four or six capacitors, and space.
Currents are motor-wire current per motor, all four loaded.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from math import sqrt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "heat-path"))
import heat_path as H

H.SINK[8] = 1.82                                   # K/W, extrapolated: estimate
H.sink_r = lambda h, v, d: H.SINK[h] * (40 / 36) ** 2 * sqrt(3.05 / v) * d + 0.05
PAD = "7.5 W/mK, 1.0 mm"


def burst(b, v, i0, sink, longest=20):
    start = H.run(b, i0, v, sink=sink, pad=PAD)
    if not H.ok(start):
        return "no 25 A"
    for now, tj, tb in H.run(b, 45, v, sink=sink, pad=PAD, start=start, seconds=longest)["trace"]:
        if tj > H.TJ_MAX or tb > H.TB_MAX:
            return f"{now:.0f} s"
    return f"over {longest} s"


def case(a):
    side, sink, v, oz, khz = a
    cells = []
    for k in (2, 1, 0):
        b = H.Board(k, side=side, oz=oz, **({"f": khz * 1e3} if khz else {}))
        cells.append(f"{H.rating(b, v, sink=sink, pad=PAD):3.0f} A, burst {burst(b, v, 25, sink):9s}")
    return (f"{side} mm, {f'{sink} mm heatsink' if sink else 'bare':14s} {v:2d} m/s, {oz} oz inner, "
            f"{f'{khz} kHz' if khz else '48 kHz'}: " + " | ".join(cells))


def peak(lead, i, cans):
    """Bus peak at a sudden cut, battery connected, no lead resistance"""
    c, esr, v, dt, top = 470e-6 * cans, .016 / cans, 25.2, 1e-8, 0
    while i > 0:
        top = max(top, v + i * esr)
        i += (25.2 - v - i * esr) / lead * dt
        v += i / c * dt
    return top


if __name__ == "__main__":
    print("Continuous current and burst time: unfavourable | expected | favourable")
    jobs = [(42, None, 10, 2, 0), (42, 8, 5, 2, 0), (42, 8, 10, 2, 0), (42, 12, 5, 2, 0), (42, 12, 10, 2, 0),
            (42, 12, 5, 1, 0), (42, 12, 10, 1, 0), (42, 12, 5, 2, 24), (36, 12, 5, 2, 0), (36, 12, 10, 2, 0)]
    with ProcessPoolExecutor() as pool:
        print(*pool.map(case, jobs), sep="\n")
    print("\nCapacitors, propeller load, motor that reaches 45 A, A each (rated 3.8 A); bus peak at a 180 A cut, 0.7 / 1.0 uH")
    for n in (3, 4, 6):
        d = sqrt(25 / 45)                              # throttle at which such a motor takes 25 A
        each = [2 * 25 * sqrt(d * (1 - d)) / n, 2 * 45 * 0.2582 * 1.065 / n]   # 0.2582 = max of d^2 sqrt(d (1 - d))
        print(f"  {n} cans: {each[0]:.1f} A at steady 25 A, {each[1]:.1f} A worst in a burst; {peak(.7e-6, 180, n):.1f} / {peak(1e-6, 180, n):.1f} V")
    print("\nSpace at 70 % fill, mm2 left over: all parts 1951 mm2, holes 132, wire pads 180 (smaller than before)")
    for s in (36, 40, 42, 43, 44):
        print(f"  {s} x {s}: {1.4 * ((s - 1) ** 2 - 132 - 180) - 1951:.0f}")
