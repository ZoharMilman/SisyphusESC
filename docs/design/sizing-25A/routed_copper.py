"""25 A rating with the copper of the 47 mm placement instead of the first estimates. Run: python routed_copper.py

Plane and phase resistances come from ../fit-test/copper_plan.py, raised by 70/61 for the thinner finished inner copper.
"""
from sizing import H, PAD, burst

INNER = 70 / 61
PLANES = 1.1 * (4.40 + 1.92 + 1.48) / 100 ** 2 * INNER  # ohm at 100 C: battery, motor supply, ground at 100 A; 10 % for holes of signal vias (estimate)
DUTY = 0.75                                            # a motor that can reach 45 A takes 25 A at about 75 % throttle
PHASE = 2 * (0.2 + 0.2 + 1.49 * INNER) / 3             # mohm, two of three phases; A and B estimated

if __name__ == "__main__":
    for name, new, share in (("first estimate, battery 100 A", False, 1), ("47 mm placement, battery 100 A", True, 1), ("47 mm placement, battery 75 A", True, DUTY ** 2)):
        for v in (5, 10):
            cells = []
            for k in (2, 1, 0):
                b = H.Board(k, side=47 if new else 42, oz=2, **({"phase copper": PHASE * (0.85, 1, 1.3)[k]} if new else {}))
                old = b.r_plane
                if new:
                    b.r_plane = PLANES * share * (0.85, 1, 1.3)[k]
                cells.append(f"{H.rating(b, v, sink=12, pad=PAD):3.0f} A, burst {burst(b, v, 25, 12):9s}")
            print(f"{name:31s} {v:2d} m/s, 12 mm heatsink: " + " | ".join(cells), f"| planes {b.r_plane * 1e3:.2f} mohm (model's own {old * 1e3:.2f})")
