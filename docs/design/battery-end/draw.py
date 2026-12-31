"""Battery end, to scale in mm: seen through the board from the transistor side, two pads, battery leads, six capacitors. Run: python draw.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle as R

fig, ax = plt.subplots(figsize=(9, 8.2), layout="constrained")
S = 23.5
ax.add_patch(R((-S, -S), 32, 22, fc="#e8efe6", ec="#456", lw=1.5))
ax.text(-7.5, -4, "main board, seen from the transistor side\n(battery pads are on the other side)", ha="center", fontsize=8.5, color="#456")
RED, BLK, CU = "#c0392b", "#333333", "#c98b4a"
pads = {"+": (-19.9, -19.9, RED), "–": (-10.1, -20.15, BLK)}
for k, (x, y, col) in pads.items():
    ax.add_patch(R((x - 3, y - 3), 6, 6, fc=CU, ec=col, lw=2, zorder=3))
    ax.text(x, y + 1.7, k, ha="center", va="center", fontsize=15, color=col, zorder=6, weight="bold")
# battery leads, 10 AWG, in the outer half of each pad; bank links, 14 AWG, in the inner half
for x0, y0, x1, y1, w, col in ((-21.3, -19, -21.3, -56, 3.0, RED), (-8.6, -19, -8.6, -56, 3.0, BLK),
                               (-18.2, -19.6, -18.2, -29.6, 1.9, RED), (-11.8, -19.6, -11.8, -29.6, 1.9, BLK)):
    ax.add_patch(R((x0 - w / 2, y1), w, y0 - y1, fc=col, alpha=.55, zorder=4))
ax.add_patch(R((-19.2, -32.6), 42.5, 3, fc="#b9a7a0", ec="#555", zorder=2))
ax.text(23.8, -31.1, "plus bar over minus bar,\ninsulation between", va="center", fontsize=9)
for i in range(3):
    x = -5.5 + 10.6 * i
    ax.add_patch(R((x, -48), 10, 12.5, fc="#cfd8e3", ec="#456", zorder=1))
    for l in (2.5, 7.5):
        ax.plot([x + l] * 2, [-35.5, -31.5], color="#777", lw=2, zorder=3)
    ax.text(x + 5, -41.8, "2 x 470 uF\n35 V", ha="center", va="center", fontsize=8.5)
ax.text(10, -50, "six capacitors lying flat: three on top, three underneath", ha="center", fontsize=9)
ax.annotate("cable tie holds both\nleads to the frame", (-21.3, -52), (-2, -55), arrowprops=dict(arrowstyle="->"), fontsize=9, va="center")
ax.annotate("", (-16.9, -16.2), (-13.1, -16.2), arrowprops=dict(arrowstyle="<->"))
ax.text(-15, -15.5, "3.8 mm", ha="center", fontsize=9)
ax.annotate("", (-15, -23.5), (-15, -29.6), arrowprops=dict(arrowstyle="<->"))
ax.text(-14.6, -27.6, "6 mm", fontsize=9)
ax.text(-23.4, -57.8, "battery + and –, 10 AWG", fontsize=9)
ax.set_xlim(-27, 41); ax.set_ylim(-59, 0); ax.set_aspect("equal"); ax.set_xlabel("mm from board centre"); ax.set_ylabel("mm")
ax.set_title("Battery end: one battery lead and one capacitor link on each pad", fontsize=12)
fig.savefig("battery-end.png", dpi=130)
