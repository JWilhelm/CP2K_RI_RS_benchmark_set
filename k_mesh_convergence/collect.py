#!/usr/bin/env python3
"""Reads the outputs of the k-mesh series and writes results.csv: energies (hartree per cell) and band gaps (eV).
Usage: collect.py <folder of the runs> > results.csv"""
import glob
import os
import re
import sys


def last(pattern, text):
    found = re.findall(pattern, text, flags=re.M)
    return found[-1] if found else ""


def gaps_from_band_file(path):
    """smallest gap, smallest direct gap and gap at the Gamma point (first k-point) of a hybrid functional"""
    vbm, cbm = [], []
    for block in open(path).read().split("#  Point")[1:]:
        rows = [line.split() for line in block.splitlines() if re.match(r"^ +\d+ +-?\d+\.\d+ +\d+\.\d+ *$", line)]
        occupied = [float(e) for _, e, f in rows if float(f) > 1.0]
        empty = [float(e) for _, e, f in rows if float(f) < 1.0]
        vbm.append(max(occupied)); cbm.append(min(empty))
    return f"{min(cbm) - max(vbm):.4f}", f"{min(c - v for v, c in zip(vbm, cbm)):.4f}", f"{cbm[0] - vbm[0]:.4f}"


def g0w0_gap_at_gamma(path):
    """G0W0 gap at the Gamma point, the first k-point of the file"""
    block = open(path).read().split("kpoint:")[1]
    rows = [line.split() for line in block.splitlines() if "(occ)" in line or "(vir)" in line]
    energy = lambda kind: [float(row[7]) for row in rows if row[1] == kind]
    return f"{min(energy('(vir)')) - max(energy('(occ)')):.4f}"


print("material,method,mesh,N,total_energy_hartree,rpa_correlation_hartree,smallest_gap_eV,direct_gap_eV,gap_at_gamma_eV,time_s,status")
for folder in sorted(glob.glob(f"{sys.argv[1]}/*/*")):
    system, mesh = folder.split("/")[-2:]
    material, method = system.split("_")
    text = open(f"{folder}/run.out", errors="replace").read() if os.path.exists(f"{folder}/run.out") else ""
    code = "finished" if "PROGRAM ENDED" in text else "stopped"
    if "SCF run NOT converged" in text:
        code += " SCF not converged"
    total = last(r"^ ENERGY\| Total FORCE_EVAL.*?(-\d+\.\d+)\s*$", text)
    rpa = last(r"^ RI-RS-RPA\| .*[Cc]orrelation.*?(-\d+\.\d+)\s*$", text)
    smallest = last(r"^ G0W0.*indirect band gap \(eV\): +(\S+)$", text)
    direct = last(r"^ G0W0.* direct band gap \(eV\): +(\S+)$", text)
    at_gamma = ""
    if os.path.exists(f"{folder}/run.bs"):
        smallest, direct, at_gamma = gaps_from_band_file(f"{folder}/run.bs")
    if os.path.exists(f"{folder}/bandstructure_SCF_and_G0W0"):
        at_gamma = g0w0_gap_at_gamma(f"{folder}/bandstructure_SCF_and_G0W0")
    print(",".join([material, method, {"o": "odd", "s": "even, shifted", "g": "even, GAMMA_CENTERED"}[mesh[0]].replace(",", ""),
                    str(int(mesh[1:])), total, rpa, smallest, direct, at_gamma, last(r"^ CP2K +\d.* (\S+)$", text), code]))
