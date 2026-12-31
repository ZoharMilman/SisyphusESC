"""Detailed circuit of motor channel 1, taken part by part from the KiCad netlist.

The processor pins follow the gate pattern recorded from AM32 (trace.csv of cases.py).
Every resistor, capacitor and diode on the motor sheet becomes a circuit element
between the nets it is drawn on, so a wrong connection shows up as wrong behaviour.
Transistor, driver and amplifier are behavioural models fitted to their datasheets.
Wire and package inductances are estimates: the layout does not exist yet.
"""
import csv
import ctypes as ct
import json
import os
import re
from pathlib import Path

UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6}
MOTOR = "/Motor 1/"

# CSD88584Q5DC, one transistor (TI SLPS598E): VGS(th) 1.7 V, 0.68 mohm typ at 10 V, QG 137 nC, QGD 26 nC,
# QGS 24 nC, Coss 957 pF, RG 1 ohm, VSD 0.75 V at 30 A, Qrr 34 nC
FET = ("VDMOS(nchan Vto={vto} Kp=400 Rd={rd} Rs=0.1m Rg={rg} Cgdmax=3n Cgdmin=0.45n A=0.12 Cgs=9n Cjo=1.9n M=0.5 VJ=0.8 "
       "Is=8p N=1.02 Rb=0.2m TT=6n BV=46 IBV=1 Ksubthres=0.1)")

DEFAULT = dict(
    vto=1.7, rds=0.68e-3, rg=1.0, i_src=0.6, i_snk=0.6, r_src=3.8, r_snk=1.8, t_prop=40e-9,
    reg_ilim=55e-3, reg_set=12.2, reg_drop=0.5, trip=0.0, t_deglitch=4.4e-6, uvlo_reg=5.4, uvlo_boot=4.9,
    l_loop=0.6e-9, l_cap=0.5e-9, l_shunt=2e-9, l_src=0.1e-9, l_gate=1e-12, r_batt=0.02, l_batt=0.5e-6, l_bank=5e-9, esr_bank=3.5e-3,
    derate_10u=0.35, derate_1u50=0.45, derate_boot=0.45, derate_reg=0.7, other_caps=1.0, rint=170)


def val(v):
    m = re.match(r"([\d.]+)\s*(mohm|ohm|[pnu]F|k)?", v.replace("4 x ", ""))
    n, u = float(m[1]), m[2] or ""
    return n * {"mohm": 1e-3, "k": 1e3}.get(u, UNIT.get(u[:1], 1) if u.endswith("F") else 1)


def node(net):
    if net == "GND":
        return "0"
    return re.sub(r"[^a-z0-9]", "_", net.replace(MOTOR, "").lower()).strip("_")


class Deck:
    def __init__(self, netlist, **kw):
        self.net = json.loads(Path(netlist).read_text())
        # what-if values without touching the drawing: CHANGE="R1=10 ohm,R97=2k"
        for x in filter(None, os.environ.get("CHANGE", "").split(",")):
            self.net["components"][x.split("=")[0]]["value"] = x.split("=")[1]
        self.p = {**DEFAULT, **kw}
        self.lines, self.ic, self.used = [], {}, []
        self.pin = {}
        for n, pins in self.net["nets"].items():
            for x in pins:
                self.pin[x["ref"], x["pin"]] = node(n)

    def add(self, s):
        self.lines.append(s)

    def parts(self):
        """Every part on the motor 1 sheet, plus the shared battery capacitors."""
        p, C = self.p, self.net["components"]
        refs = {x["ref"] for n, v in self.net["nets"].items() if n.startswith(MOTOR) for x in v}
        refs |= {x["ref"] for x in self.net["nets"]["+BATT"] if x["ref"][0] == "C" and
                 self.pin.get((x["ref"], "2")) == "0"}
        for r in sorted(refs):
            c, v = C[r], C[r]["value"]
            a, b = self.pin.get((r, "1")), self.pin.get((r, "2"))
            if v == "empty" or r[0] == "J":
                continue
            self.used.append(r)
            if r.startswith("RN"):
                for k in range(1, 5):
                    x, y = self.pin[r, str(k)], self.pin[r, str(9 - k)]
                    if not x.startswith("unconnected"):
                        self.add(f"R{r}_{k} {x} {y} {val(v)}")
            elif r.startswith("RS"):
                self.add(f"L{r} {a} {r}_i {p['l_shunt']} ic=0")
                self.add(f"R{r} {r}_i {b} {val(v)}")
            elif r.startswith("RT"):
                self.add(f"R{r} {a} {b} 4k")
            elif r[0] == "R":
                self.add(f"R{r} {a} {b} {max(val(v), 1e-3)}")
            elif r[0] == "C":
                k = val(v)
                if a in ("batt", "vm"):
                    k *= p["derate_10u"] if k > 5e-6 else p["derate_1u50"] if k > 5e-7 else 0.8
                    self.add(f"L{r} {a} {r}_l {p['l_cap']} ic=0")
                    self.add(f"R{r}e {r}_l {r}_e 4m")
                    self.add(f"C{r} {r}_e {b} {k}")
                    self.ic[f"{r}_e"] = self.ic[f"{r}_l"] = "vb"
                else:
                    if (a, b)[0].startswith("boot"):
                        k *= p["derate_boot"]
                    if a == "reg12" and k > 1e-6:
                        k *= p["derate_reg"]
                    self.add(f"C{r} {a} {b} {k}")
            elif r[0] == "D":
                self.add(f"D{r} {b} {a} BAT46")            # pin 1 cathode, pin 2 anode
            elif r[0] == "Q":
                q = {n: self.pin[r, n] for n in ("1", "2", "3", "12", "22", "27")}
                self.add(f"X{r} {q['1']} {q['2']} {q['3']} {q['12']} {q['22']} {q['27']} HALFBRIDGE")
            elif c["lib"].endswith("STDRIVE101"):
                want = [21, 17, 13, 22, 18, 14, 23, 19, 15, 24, 20, 16, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6, 25]
                self.add(f"X{r} " + " ".join(self.pin[r, str(k)] for k in want) + " STDRIVE101")
            elif c["lib"].endswith("INA186A3IDCKR"):
                g = {x["function"].split("_")[0]: n for n, v2 in self.net["nets"].items() for x in v2 if x["ref"] == r}
                self.add(f"X{r} {node(g['IN+'])} {node(g['IN-'])} {node(g['OUT'])} {node(g['VS'])} {node(g['REF'])} INA186A3")

    def models(self):
        p = self.p
        tr = lambda g, d, s: ""
        self.add(".model FET " + FET.format(vto=p["vto"], rg=p["rg"], rd=max(p["rds"] - 0.40e-3, 0.05e-3)))
        self.add(".model BAT46 D(Is=0.5u N=1.05 Rs=2.2 Cjo=10p TT=5n BV=100)")
        self.add(".model DLOG D(Is=1e-12 N=1 Rs=1)")
        self.add(f""".subckt HALFBRIDGE gh sh sw pg gl vin
Lvin vin d1 {p['l_loop'] / 2} ic=0
Lgh gh g1 {p['l_gate']} ic=0
Rlgh gh g1 1k
Mh d1 g1 s1 FET
Rkh sh s1 1m
Ls1 s1 sw {p['l_src']} ic=0
Rls1 s1 sw 0.2
Lsw sw d2 {p['l_src']} ic=0
Rlsw sw d2 0.2
Lgl gl g2 {p['l_gate']} ic=0
Rlgl gl g2 1k
Ml d2 g2 s2 FET
Lpg s2 pg {p['l_loop'] / 2} ic=0
Rpg s2 pg 0.5
Rvin vin d1 0.5
.ends""")
        # one gate output: current-limited pull-up and pull-down of the stated resistance
        leg = []
        for k in (1, 2, 3):
            leg.append(f"""Rih{k} ih{k} ls 200k
Ril{k} il{k} ls 200k
Bch{k} ch{k} 0 V = 0.5+0.5*tanh((V(ih{k},ls)-1.4)/0.05)
Bcl{k} cl{k} 0 V = 0.5+0.5*tanh((V(il{k},ls)-1.4)/0.05)
Rch{k} ch{k} xh{k} 1k
Cch{k} xh{k} 0 {p['t_prop'] / 0.69e3}
Bxh{k} dh{k} 0 V = 0.5+0.5*tanh((V(xh{k})-0.5)/0.05)
Rcl{k} cl{k} xl{k} 1k
Ccl{k} xl{k} 0 {p['t_prop'] / 0.69e3}
Bxl{k} dl{k} 0 V = 0.5+0.5*tanh((V(xl{k})-0.5)/0.05)
Bub{k} ub{k} 0 V = 0.5+0.5*tanh((V(b{k},o{k})-{p['uvlo_boot']})/0.05)
Beh{k} eh{k}r 0 V = V(dh{k})*(1-V(cl{k}))*V(ub{k})*V(ok)
Bel{k} el{k}r 0 V = V(dl{k})*(1-V(ch{k}))*V(ok)
Reh{k} eh{k}r eh{k} 1k
Ceh{k} eh{k} 0 3p
Rel{k} el{k}r el{k} 1k
Cel{k} el{k} 0 3p
Bhu{k} b{k} gh{k} I = V(eh{k})*{p['i_src']}*tanh(V(b{k},gh{k})/{p['i_src'] * p['r_src']})
Bhd{k} gh{k} o{k} I = (1-V(eh{k}))*{p['i_snk']}*tanh(V(gh{k},o{k})/{p['i_snk'] * p['r_snk']})
Blu{k} rg gl{k} I = V(el{k})*{p['i_src']}*tanh(V(rg,gl{k})/{p['i_src'] * p['r_src']})
Bld{k} gl{k} ls I = (1-V(el{k}))*{p['i_snk']}*tanh(V(gl{k},ls)/{p['i_snk'] * p['r_snk']})
Dbi{k} rg bi{k} DLOG
Rbi{k} bi{k} b{k} {p['rint']}
Ibq{k} b{k} o{k} 225u
Bdh{k} oc{k} 0 V = 0.5+0.5*tanh((V(eh{k})*V(vs,o{k})+V(el{k})*V(o{k},ls)-V(sc,ls)-({p['trip']}))/0.01)""")
        self.add(f""".subckt STDRIVE101 b1 b2 b3 gh1 gh2 gh3 o1 o2 o3 gl1 gl2 gl3 ih1 ih2 ih3 il1 il2 il3 cp dt sc vs rg nf ls
{chr(10).join(leg)}
Rcp cp ls 1meg
Rdt dt ls 1meg
Rsc sc ls 450k
Breg vs rg I = {p['reg_ilim']}*0.5*(1+tanh((min({p['reg_set']}, V(vs,ls)-{p['reg_drop']})-V(rg,ls))/0.05))
Bok uvx 0 V = 0.5+0.5*tanh((V(rg,ls)-{p['uvlo_reg']}-0.1*(1-V(uvr)))/0.003)
Ruv uvx uvr 1k
Cuv uvr 0 100p
* short-circuit timer: 1 V after the deglitch time, reset at once when the drop is normal
Btm 0 tm I = max(V(oc1),max(V(oc2),V(oc3)))*1n/{p['t_deglitch']} - (1-max(V(oc1),max(V(oc2),V(oc3))))*V(tm)*0.05
Ctm tm 0 1n
Rtm tm 0 1g
* latch
Blt ltr 0 V = 0.5+0.5*tanh((V(tm)+2*V(lt)-1)/0.02)
Rlt ltr lt 5k
Clt lt 0 1p
Bld0 ltx 0 V = V(lt)
Rld0 ltx ltd 29k
Cld0 ltd 0 10p
Bok2 ok 0 V = V(uvr)*(0.5-0.5*tanh((V(ltd)-0.5)/0.05))
Bnf nf 0 I = V(lt)*V(nf)/50
.ends
.subckt INA186A3 inp inn out vs ref
Rip inp 0 2.3meg
Rin inn 0 2.3meg
Bx x 0 V = max(0.005, min(V(vs)-0.02, V(ref)+100*V(inp,inn)))
Rx x y 1k
Cx y 0 3.5n
Bo o 0 V = V(y)
Ro o out 10
.ends""")

    def supply(self, vb0, ibatt0, ocv):
        p = self.p
        self.add(f"Vocv ocv 0 {ocv}")
        self.add(f"Rocv ocv ocv1 {p['r_batt']}")
        self.add(f"Locv ocv1 pack {p['l_batt']} ic={ibatt0}")
        self.add(f"Rbk pack bk {p['esr_bank']}")
        self.add("Cbk bk 0 2820u")
        self.add(f"Lbk pack _batt {p['l_bank']} ic={ibatt0}".replace("_batt", "batt"))
        self.add(f"Rlbk pack batt 1")
        self.ic.update(ocv=ocv, ocv1=vb0, pack=vb0, bk=vb0, batt=vb0)
        self.add("V33 3v3 0 3.3")

    def processor(self, rows, t0):
        """Pins of U1 by their port names, driven with what AM32 did."""
        want = {"ha": "PA10", "hb": "PA9", "hc": "PA8", "la": "PB15", "lb": "PB14", "lc": "PB13"}
        by = {x["function"].rsplit("_", 1)[0]: node(n) for n, v in self.net["nets"].items() for x in v if x["ref"] == "U1"}
        self.mcu = by
        for col, port in want.items():
            pts, last = [], None
            for r in rows:
                v, t = int(r[col]), max(0.0, float(r["t"]) - t0)
                if last is None:
                    pts.append((0, v))
                elif v != last and t > pts[-1][0]:
                    pts += [(t, last), (t + 5e-9, v)]
                last = v
            self.add(f"V{port} mcu_{col} 0 PWL(" + " ".join(f"{t:.9g} {3.3 * v}" for t, v in pts) + ")")
            self.add(f"Rmcu_{col} mcu_{col} {by[port]} 30")

    def motor(self, rows, t0, R, L, i0=True, kv_scale=1):
        dt_row = (float(rows[-1]["t"]) - t0) / (len(rows) - 1)
        for k, ph in enumerate("abc"):
            step = max(1, len(rows) // 400)
            pts = " ".join(f"{k2 * step * dt_row:.9g} {float(r['b' + ph]):.4g}" for k2, r in enumerate(rows[::step]))
            r0 = rows[0]
            self.add(f"Vsense_{ph} phase_{ph} m{ph}0 0")
            self.add(f"Rm{ph} m{ph}0 m{ph}1 {R}")
            self.add(f"Lm{ph} m{ph}1 m{ph}2 {L} ic={float(r0['i' + ph]) if i0 else 0}")
            self.add(f"Rmd{ph} m{ph}1 m{ph}2 2k")
            self.add(f"Ve{ph} m{ph}2 star PWL({pts})")
        self.add("Rstar star 0 10meg")

    def text(self, tend, dt, save):
        # start values belong to the capacitors, not to nodes: nothing is forced, and the rest settles in 1 us
        lines = []
        vb = self.ic["batt"]
        for x in self.lines:
            w = x.split()
            if w[0][0] == "C" and len(w) == 4 and "\n" not in x:
                g = lambda n: 0 if n in ("0", "ls") else vb if n == "vm" or self.ic.get(n) == "vb" else self.ic.get(n, 0)
                x += f" ic={g(w[1]) - g(w[2]):.6g}"
            lines.append(x)
        return "\n".join(["* motor channel 1 from the KiCad netlist"] + lines +
                         [".options method=gear reltol=5e-3 chgtol=1e-11 abstol=1e-4 vntol=1e-3 itl4=200 gmin=1e-9 cshunt=1e-12",
                          ".save " + " ".join(save), f".tran {dt} {tend} 0 {dt * 10} uic", ".end"])


_lib = None


def solve(text, out):
    """Run one deck in this process and write the saved vectors as columns."""
    global _lib
    _lib = ct.CDLL("libngspice.so.0")
    log = []
    CH = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    EX = ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)
    keep = CH(lambda s, i, u: (log.append(s.decode(errors="replace")), 0)[1])
    ex = EX(lambda *a: 0)
    solve.keep = (keep, ex)
    _lib.ngSpice_Init(keep, None, ex, None, None, None, None)
    lines = [x.encode() for x in text.split("\n")]
    arr = (ct.c_char_p * (len(lines) + 1))(*lines, None)
    if _lib.ngSpice_Circ(arr):
        raise SystemExit("\n".join(log[-20:]))
    cmd = lambda s: _lib.ngSpice_Command(s.encode())
    cmd("run")
    cmd("set wr_singlescale")
    cmd("set wr_vecnames")
    cmd(f"wrdata {out} all")
    bad = [x for x in log if re.search("error|abort|singular|too small|warning", x, re.I)]
    return bad


def read(out):
    f = open(out)
    names = f.readline().split()
    cols = [[] for _ in names]
    for line in f:
        for c, x in zip(cols, line.split()):
            c.append(float(x))
    return dict(zip(names, cols))
