#!/usr/bin/env python3
"""Draws the figures of the k-mesh series from results.csv. Usage: figures.py results.csv <folder for the figures>"""
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

HARTREE_MEV = 27211.386
MESHES = [("odd", "odd $N$ (with Γ)", "o", "#0072B2"), ("even shifted", "even $N$, without GAMMA_CENTERED (no Γ)", "s", "#D55E00"),
          ("even GAMMA_CENTERED", "even $N$, GAMMA_CENTERED (with Γ)", "^", "#009E73")]
GAP, GAMMA_GAP, TOTAL, RPA = "smallest_gap_eV", "gap_at_gamma_eV", "total_energy_hartree", "rpa_correlation_hartree"
METHOD = {"PBE0": "PBE0", "HSE06": "HSE06", "GW": "$G_0W_0$@PBE", "RPA": "RPA correlation energy"}
QUANTITY = {GAP: "{}: smallest\nband gap (meV)", GAMMA_GAP: "{}: band gap\nat Γ (meV)", TOTAL: "{} total energy\n(meV/atom), see (*)", RPA: "{}\n(meV/atom), see (*)"}
ATOMS = {"Si": 2, "MgO": 2, "hBN": 2, "Al": 1}
TITLE = {"Si": "Si", "MgO": "MgO", "hBN": "hBN monolayer", "Al": "Al"}
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 9, "mathtext.fontset": "custom", "mathtext.it": "Liberation Sans:italic",
                     "mathtext.rm": "Liberation Sans"})

rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["status"] == "finished"]


def values(material, method, quantity, mesh):
    return sorted((int(r["N"]), float(r[quantity])) for r in rows if (r["material"], r["method"], r["mesh"]) == (material, method, mesh) and r[quantity])


def tick_step(span):
    return next((s for p in range(0, 6) for s in (10**p, 2 * 10**p, 5 * 10**p) if span / s <= 6), 10**6)


def draw(path, panels, columns, dimension, smallest_n=2, reference=None):
    """one panel per (material, method, quantity); energies are relative to the densest mesh that contains the Gamma point"""
    n_rows = -(-len(panels) // columns)
    fig, axes = plt.subplots(n_rows, columns, figsize=(3.1 * columns, 2.6 * n_rows + (0.7 if columns == 3 else 1.0)), squeeze=False)
    for i, (ax, (material, method, quantity)) in enumerate(zip(axes.flat, panels)):
        data = {mesh: [v for v in values(material, method, quantity, mesh) if v[0] >= smallest_n] for mesh, *_ in MESHES}
        densest = max(data["odd"] + data["even GAMMA_CENTERED"], default=(0, 0.0))
        shown = []
        for mesh, label, marker, colour in MESHES:
            scale = 1000.0 if quantity in (GAP, GAMMA_GAP) else HARTREE_MEV / ATOMS[material]
            y = [(e if quantity in (GAP, GAMMA_GAP) else e - densest[1]) * scale for _, e in data[mesh]]
            ax.plot([n for n, _ in data[mesh]], y, marker + "-", color=colour, label=label, markersize=4.5, linewidth=1)
            shown += y
        ax.set_ylabel(QUANTITY[quantity].format(METHOD[method]))
        ax.set_xlabel(f"$N$ of the {'×'.join(['$N$'] * dimension)} k-mesh")
        ax.xaxis.set_major_locator(MultipleLocator(2 if data["odd"][-1:] < [(14, 0)] else 5))
        if shown:
            ax.yaxis.set_major_locator(MultipleLocator(tick_step(max(shown) - min(shown))))
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}".replace("-", "\u2212"))
        ax.grid(True, color="0.85", linewidth=0.5)
        ax.set_axisbelow(True)
        ax.set_title(f"({'abcdefghijkl'[i]}) {TITLE[material]}", loc="left", fontsize=9)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3 if columns == 3 else 1, frameon=True, fancybox=False, edgecolor="black", facecolor="white", framealpha=1)
    if reference:
        fig.text(0.01, 0.01, f"(*) relative to the {reference} mesh with GAMMA_CENTERED", fontsize=9)
    fig.tight_layout(rect=(0, 0.25 / fig.get_figheight() if reference else 0, 1, 1 - (0.36 if columns == 3 else 0.72) / fig.get_figheight()))
    fig.savefig(path, dpi=200)


out = sys.argv[2]
draw(f"{out}/band_gaps_crystals.png", [(m, x, GAP) for m in ("Si", "MgO") for x in ("PBE0", "HSE06", "GW")], 3, 3)
draw(f"{out}/energies_crystals.png", [(m, x, q) for m in ("Si", "MgO") for x, q in (("PBE0", TOTAL), ("HSE06", TOTAL), ("RPA", RPA))], 3, 3, smallest_n=4, reference="10×10×10")
draw(f"{out}/monolayer.png", [("hBN", x, GAP) for x in ("PBE0", "HSE06", "GW")] + [("hBN", x, q) for x, q in (("PBE0", TOTAL), ("HSE06", TOTAL), ("RPA", RPA))], 3, 2, reference="12×12")
draw(f"{out}/energies_metal.png", [("Al", "HSE06", TOTAL), ("Al", "RPA", RPA)], 2, 3, reference="20×20×20")
draw(f"{out}/g0w0_gap_at_gamma.png", [("Si", "GW", GAMMA_GAP), ("MgO", "GW", GAMMA_GAP)], 2, 3)
