"""Replay a gate pattern recorded from AM32 through the detailed circuit and judge the gate signals.

Run: python detail.py NETLIST.json CASES_OUT_DIR WORK_DIR [circuit] [name ...]
"circuit" leaves out every guess about pads, tracks and the shunt's own inductance: is the schematic right?
"""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import spice

SLOW_R, SLOW_L = 0.030, 15e-6
HOT = dict(rds=0.95e-3 * 1.45, i_src=0.3, i_snk=0.3, r_src=6.1, r_snk=3.0, vto=1.2, rg=2.0)   # weak driver, hot, lowest threshold
STRONG = dict(vto=1.2, i_src=0.75, i_snk=0.75)                # strongest driver on the lowest threshold
COLD = dict(rds=0.55e-3, vto=2.0)
BIG_BAG = dict(derate_boot=1.0)          # full 1 uF bootstraps load the gate supply hardest

NO_LAYOUT = dict(l_loop=1e-12, l_cap=1e-12, l_shunt=1e-12, l_src=1e-12, l_bank=1e-12)

RUNS = {
    # name: (recording, first s, length s, model values, short circuit)
    "cruise": ("trace_cruise", 0, 130e-6, {}, None),
    "cruise_weak": ("trace_cruise", 0, 130e-6, HOT, None),
    "cruise_strong": ("trace_cruise", 0, 130e-6, STRONG, None),
    "punch_strong": ("trace_punch", 0, 130e-6, STRONG, None),
    "full": ("trace_full", 0, 200e-6, {}, None),
    "punch": ("trace_punch", 0, 130e-6, {}, None),
    "punch_weak": ("trace_punch", 0, 130e-6, HOT, None),
    "low_battery": ("trace_4s", 0, 200e-6, {}, None),
    "low_battery_weak": ("trace_4s", 0, 200e-6, HOT, None),
    "wake": ("trace_wake", 0, 2.6e-3, dict(BIG_BAG, wake=1), None),
    "wake_4s": ("trace_wake_4s", 0, 2.6e-3, dict(BIG_BAG, wake=1), None),
    "short_wires": ("trace_cruise", 0, 130e-6, dict(trip=0.0), (0.2e-6, 10e-3, "phase")),
    "short_wires_slow_cold": ("trace_cruise", 0, 130e-6, dict(COLD, trip=0.105, t_deglitch=6.45e-6), (0.2e-6, 10e-3, "phase")),
    "short_pads": ("trace_cruise", 0, 130e-6, dict(trip=0.0), (0.05e-6, 3e-3, "phase")),
    "short_ground": ("trace_cruise", 0, 130e-6, dict(trip=0.0), (0.2e-6, 10e-3, "ground")),
}


def one(args):
    netlist, src, work, name, change = args
    rec, first, length, kw, short = RUNS[name]
    kw = {**kw, **change}
    wake = kw.pop("wake", 0)
    rows = list(csv.DictReader(open(Path(src) / rec / "trace.csv")))
    t0 = float(rows[0]["t"]) + first
    rows = [r for r in rows if t0 <= float(r["t"]) <= t0 + length and r["theta"]]
    r0 = rows[0]
    f = lambda k: float(r0[k])
    d = spice.Deck(netlist, **kw)
    d.parts()
    d.models()
    ocv = 12.0 if "4s" in rec else 25.2
    d.supply(f("vbus"), 0 if wake else max(0, sum(float(r["ibus"]) for r in rows) / len(rows)), ocv)
    d.processor(rows, t0)
    d.motor(rows, t0, SLOW_R, SLOW_L)
    v = {x: f(y) for x, y in (("a", "va"), ("b", "vb_"), ("c", "vc"))}
    for k, ph in enumerate("abc"):
        for n in ("phase_", "sh_"):
            d.ic[n + ph] = v[ph]
        d.ic["boot_" + ph] = v[ph] + (0 if wake else f("boot" + ph))
        d.ic["bemf_" + ph] = f("c" + ph)
        q = f"xq{k + 1}."
        d.ic.update({q + "d1": f("vbus"), q + "s1": v[ph], q + "d2": v[ph], q + "s2": 0})
        up = 0 if wake else 1
        d.ic["gh_" + ph] = d.ic["ghs_" + ph] = v[ph] + 11 * up * f("h" + ph)
        d.ic["gl_" + ph] = d.ic["gls_" + ph] = 12 * up * f("l" + ph)
        for a_, m in enumerate(("m" + ph + "0", "m" + ph + "1")):
            d.ic[m] = v[ph]
    d.ic.update(reg12=0 if wake else f("reg12"), boot_supply=0 if wake else f("reg12"), scref=0.367, nfault=3.3,
                neutral=f("n"), vbus_sense=f("vbus") / 11)
    if short:
        # short the switching phase, 1 us after its high side has switched on, to the phase held low or to ground
        L, R, to = short
        k = next(k for k in range(100, len(rows)) if any(rows[k]["h" + p] == "1" and rows[k - 1]["h" + p] == "0" for p in "abc"))
        hi = next(p for p in "abc" if rows[k]["h" + p] == "1")
        lo = next(p for p in "abc" if rows[k]["l" + p] == "1" and p != hi)
        ts = float(rows[k]["t"]) - t0 + 1e-6
        d.add(f"Sshort phase_{hi} sx shc 0 SHORT\nVshc shc 0 PULSE(0 1 {ts} 10n 10n 1)\n.model SHORT SW(Vt=0.5 Vh=0.1 Ron=1m Roff=1e7)")
        d.add(f"Lshort sx sy {L} ic=0\nRshort sy {'0' if to == 'ground' else 'phase_' + lo} {R}")
        short = (ts,)
    gnd, sup = d.pin["U5", "25"], d.pin["Q1", "27"]          # driver ground, bridge supply
    nets = sorted({"batt", sup}) + ([gnd] if gnd != "0" else []) + ["reg12", "nfault", "neutral", "boot_supply", "scref", "i_raw", "i_sense", "vbus_sense"]
    nets += [f"{n}_{p}" for n in ("phase", "mcu_h", "mcu_l", "gh", "sh", "gl", "boot", "bemf", "in_h", "in_l") for p in "abc"]
    nets = [n.replace("_h_", "_h").replace("_l_", "_l") if n[:3] in ("in_", "mcu") else n for n in nets]
    save = [f"v({n})" for n in nets] + [f"vsense_{p}#branch" for p in "abc"] + (["lshort#branch"] if short else [])
    save += [f"l.xq{k}.l{s}#branch" for k in (1, 2, 3) for s in ("vin", "pg")]
    out = Path(work) / f"{name}.txt"
    deck = d.text(length, 2e-9 if not wake else 10e-9, save)
    (Path(work) / f"{name}.cir").write_text(deck)
    out.unlink(missing_ok=True)
    bad = spice.solve(deck, out)
    if not out.exists():
        return name, None, bad
    w = spice.read(out)
    return name, judge(w, rows, t0, short, gnd, sup), bad


def judge(w, rows, t0, short, gnd, sup):
    T = w["time"]
    n = len(T)
    skip = next(i for i, t in enumerate(T) if t > 1.0e-6)
    zero = [0.0] * n
    col = lambda k: zero if k == "0" else w[k]
    sub = lambda a, b: [x - y for x, y in zip(col(a), col(b))]
    r = {}
    on = 1.0
    both = lift = 0.0
    r["hs_on_min"], r["both_ns"], r["lift"] = 99, 0, 0
    r["out_min"], r["sw_max"] = 99, 0
    for p in "abc":
        gh, gl = sub(f"gh_{p}", f"sh_{p}"), sub(f"gl_{p}", gnd)
        vsw, ls = col(f"phase_{p}"), col(gnd)
        ch, cl = col(f"in_h{p}"), col(f"in_l{p}")
        hi = [x for x in gh[skip:] if x > 6]
        # gate voltage once a pulse has been on for 1 us
        run = 0
        for i in range(skip, n):
            dt = T[i] - T[i - 1]
            if gh[i] > on and gl[i] > on:
                r["both_ns"] += dt * 1e9
            run = run + dt if ch[i] - ls[i] > 2 else 0
            if run > 1e-6:
                r["hs_on_min"] = min(r["hs_on_min"], gh[i])
            if cl[i] - ls[i] < 0.5 and ch[i] - ls[i] > 1:
                r["lift"] = max(r["lift"], gl[i] if run > 60e-9 else 0)
        r["out_min"] = min(r["out_min"], min(sub(f"sh_{p}", gnd)[skip:]))
        r["sw_max"] = max(r["sw_max"], max(sub(f"phase_{p}", gnd)[skip:]))
    r["vb_min"], r["vb_max"] = min(sub(sup, gnd)[skip:]), max(sub(sup, gnd)[skip:])
    r["reg_min"] = min(sub("reg12", gnd)[skip:])
    r["reg_end"] = sub("reg12", gnd)[-1]
    r["boot_end"] = [round(sub(f"boot_{p}", f"sh_{p}")[-1], 2) for p in "abc"]
    r["ls_min"], r["ls_max"] = min(col(gnd)[skip:]), max(col(gnd)[skip:])
    # what the driver sees on inputs the processor holds still: must stay under 0.8 V or above 2.0 V
    lo, hi = -9.0, 9.0
    for s in "hl":
        for p in "abc":
            x, m = sub(f"in_{s}{p}", gnd), col(f"mcu_{s}{p}")
            still = 0
            for i in range(skip, n):
                still = still + T[i] - T[i - 1] if m[i] == m[i - 1] else 0
                if still > 0.6e-6:
                    lo, hi = (max(lo, x[i]), hi) if m[i] < 1 else (lo, min(hi, x[i]))
    r["in_low_max"], r["in_high_min"] = lo, hi
    r["in_min"] = min(min(sub(f"in_{s}{p}", gnd)[skip:]) for s in "hl" for p in "abc")
    ph = [w[f"vsense_{p}#branch"] for p in "abc"]
    r["i_max"] = max(max(abs(x) for x in c[skip:]) for c in ph)
    r["nfault_min"] = min(col("nfault")[skip:])
    fet = {k: v for k, v in w.items() if k.startswith("l.xq")}
    r["fet_max"] = max((max(map(abs, v[skip:])) for v in fet.values()), default=0)
    # mean loss of the three bridges: power in from the supply minus power out to the motor
    e = 0.0
    for i in range(skip, n):
        p_in = sum(w[f"l.xq{k}.lvin#branch"][i] for k in (1, 2, 3)) * (col(sup)[i] - col(gnd)[i])
        p_out = sum((col(f"phase_{p}")[i] - col(gnd)[i]) * c[i] for p, c in zip("abc", ph))
        e += (p_in - p_out) * (T[i] - T[i - 1])
    r["loss_w"] = e / (T[-1] - T[skip])
    # does the comparator of the drawing see what AM32 saw?
    j, good, tot = 0, 0, 0
    for row in rows[10:]:
        t = float(row["t"]) - t0
        while j < n - 1 and T[j] < t:
            j += 1
        q = "abc"[int(row["cphase"])]
        dv = col("neutral")[j] - col(f"bemf_{q}")[j]
        if abs(dv) > 0.03 and abs(float(row["n"]) - float(row["c" + q])) > 0.03:
            tot += 1
            good += (dv > 0) == (float(row["n"]) > float(row["c" + q]))
    r["comp_agree"] = good / tot if tot else None
    if short:
        c = w["lshort#branch"]
        r["short_max"] = max(map(abs, c))
        k = next((i for i in range(n) if T[i] > short[0] and col("nfault")[i] < 1.6), None)
        r["trip_us"] = None if k is None else round((T[k] - short[0]) * 1e6, 2)
    return r


if __name__ == "__main__":
    netlist, src, work, *names = sys.argv[1:]
    Path(work).mkdir(parents=True, exist_ok=True)
    change = NO_LAYOUT if "circuit" in names else {}
    names = [n for n in names if n != "circuit"] or list(RUNS)
    with ProcessPoolExecutor(2) as ex:
        for name, r, bad in ex.map(one, [(netlist, src, work, n, change) for n in names]):
            print("==", name, "" if not bad else f"({len(bad)} solver messages, last: {bad[-1][:110]})")
            for k, v in (r or {}).items():
                print(f"   {k:11s}", v if not isinstance(v, float) else f"{v:.4g}")
