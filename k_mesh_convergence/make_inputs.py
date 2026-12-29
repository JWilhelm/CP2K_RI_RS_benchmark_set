#!/usr/bin/env python3
"""Writes the inputs of the k-mesh series: <material>_<method>/<mesh>/run.inp.

Meshes: odd N (o05: contains the Gamma point), even N without GAMMA_CENTERED (s06: shifted by half a mesh
step, no Gamma point) and even N with GAMMA_CENTERED (g06). Usage: make_inputs.py <folder>"""
import os
import sys

FCC = lambda a: [(0, a / 2, a / 2), (a / 2, 0, a / 2), (a / 2, a / 2, 0)]
MATERIALS = {
    "Si": dict(cell=FCC(5.445), atoms=[("Si", 0, 0, 0), ("Si", 1.36125, 1.36125, 1.36125)], electrons={"Si": 4},
               points=[("GAMMA", 0, 0, 0), ("X", 0, 0.5, 0.5), ("L", 0.5, 0.5, 0.5)]),
    "MgO": dict(cell=FCC(4.211), atoms=[("Mg", 0, 0, 0), ("O", 2.1055, 2.1055, 2.1055)], electrons={"Mg": 10, "O": 6},
                points=[("GAMMA", 0, 0, 0), ("X", 0, 0.5, 0.5), ("L", 0.5, 0.5, 0.5)]),
    "Al": dict(cell=FCC(4.05), atoms=[("Al", 0, 0, 0)], electrons={"Al": 3}, metal=True, points=[]),
    "hBN": dict(cell=[(2.504, 0, 0), (-1.252, 2.16852761, 0), (0, 0, 15.0)], electrons={"B": 3, "N": 5}, layer=True,
                atoms=[("B", 0, 1.44568507, 7.5), ("N", 1.252, 0.72284254, 7.5)],
                points=[("GAMMA", 0, 0, 0), ("K", 0.333333333, 0.333333333, 0), ("M", 0, 0.5, 0)]),
}
MESHES = {"Si": range(2, 11), "MgO": range(2, 11), "Al": [*range(4, 18), 20], "hBN": range(3, 13)}
METHODS = {"Si": ["PBE0", "HSE06", "GW", "RPA"], "MgO": ["PBE0", "HSE06", "GW", "RPA"], "hBN": ["PBE0", "HSE06", "GW", "RPA"], "Al": ["HSE06", "RPA"]}
BASIS = {"PBE0": "DZVP-MOLOPT-SR-GTH-q{}", "HSE06": "DZVP-MOLOPT-SR-GTH-q{}", "GW": "aug-SZV-MOLOPT-GTH-q{}-tier-2", "RPA": "ccGRB-D-q{}"}

HYBRID = {"PBE0": """      &HF
        FRACTION 0.25
        &INTERACTION_POTENTIAL
          POTENTIAL_TYPE COULOMB
        &END INTERACTION_POTENTIAL
{ri}
      &END HF
      &XC_FUNCTIONAL
        &PBE
          SCALE_C 1.0
          SCALE_X 0.75
        &END PBE
      &END XC_FUNCTIONAL""", "HSE06": """      &HF
        FRACTION 0.25
        &INTERACTION_POTENTIAL
          OMEGA 0.11
          POTENTIAL_TYPE SHORTRANGE
        &END INTERACTION_POTENTIAL
{ri}
      &END HF
      &XC_FUNCTIONAL
        &PBE
          SCALE_C 1.0
          SCALE_X 0.0
        &END PBE
        &XWPBE
          OMEGA 0.11
          SCALE_X -0.25
          SCALE_X0 1.0
        &END XWPBE
      &END XC_FUNCTIONAL"""}
RI_RS = """        &RI_RS
          EPS_FILTER 1.0E-10
          &AUTO_RI
            RI_AO_RATIO 3
          &END AUTO_RI
          &GRID_OPTIMIZATION
            RS_AO_RATIO 8
          &END GRID_OPTIMIZATION
        &END RI_RS"""
PBE = "      &XC_FUNCTIONAL PBE\n      &END XC_FUNCTIONAL"
RPA = """      &WF_CORRELATION
        &RI_RS_RPA
          &RI_RS
            &AUTO_RI
            &END AUTO_RI
            &GRID_OPTIMIZATION
            &END GRID_OPTIMIZATION
          &END RI_RS
        &END RI_RS_RPA
      &END WF_CORRELATION
"""


def make(material, method, n, centred):
    m, hybrid = MATERIALS[material], method in HYBRID
    layer, metal = m.get("layer"), m.get("metal")
    mesh = f"{n} {n} {1 if layer else n}"
    special = "\n".join("          SPECIAL_POINT {} {} {} {}".format(*p) for p in m["points"])
    xc = HYBRID[method].format(ri=RI_RS) if hybrid else (RPA if method == "RPA" else "") + PBE
    bands = f"""    &PRINT
      &BAND_STRUCTURE
        ADDED_MOS 8
        FILE_NAME run.bs
        &KPOINT_SET
          NPOINTS 9
          UNITS B_VECTOR
{special}
        &END KPOINT_SET
      &END BAND_STRUCTURE
    &END PRINT
""" if hybrid and m["points"] else ""
    gw = f"""  &PROPERTIES
    &BANDSTRUCTURE
      &BANDSTRUCTURE_PATH
        NPOINTS 9
{special.replace("          SP", "        SP")}
      &END BANDSTRUCTURE_PATH
      &GW
        &RI_RS
          &AUTO_RI
          &END AUTO_RI
          &GRID_OPTIMIZATION
          &END GRID_OPTIMIZATION
        &END RI_RS
      &END GW
    &END BANDSTRUCTURE
  &END PROPERTIES
""" if method == "GW" else ""
    potential = "GTH-PBE0" if hybrid else "GTH-PBE"
    kinds = "\n".join(f"""    &KIND {e}
      BASIS_SET {BASIS[method].format(q)}
      POTENTIAL {potential}-q{q}
    &END KIND""" for e, q in m["electrons"].items())
    rows = lambda data: "\n".join("      {:2s} {:14.8f} {:14.8f} {:14.8f}".format(*r) for r in data)
    smear = "      &SMEAR ON\n        ELECTRONIC_TEMPERATURE [K] 1000\n        METHOD FERMI_DIRAC\n      &END SMEAR\n" if metal else ""
    poisson = "    &POISSON\n      PERIODIC XY\n      PSOLVER ANALYTIC\n    &END POISSON\n" if layer else ""
    eps_default = {"GW": "1.0E-12", "RPA": "1.0E-20"}.get(method, "1.0E-14")
    rpa_scf = "      CHOLESKY OFF\n      EPS_EIGVAL 1.0E-11\n" if method == "RPA" else ""
    return f"""&GLOBAL
  PRINT_LEVEL MEDIUM
  PROJECT run
  RUN_TYPE ENERGY
&END GLOBAL

&FORCE_EVAL
  METHOD Quickstep
  &DFT
    BASIS_SET_FILE_NAME BASIS_AUG_MOLOPT_GTH
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    BASIS_SET_FILE_NAME BASIS_MOLOPT_UZH
    BASIS_SET_FILE_NAME BASIS_ccGRB_UZH
    POTENTIAL_FILE_NAME POTENTIAL_UZH
    SORT_BASIS EXP
    &KPOINTS
      SCHEME MONKHORST-PACK {mesh}
{"      GAMMA_CENTERED T" + chr(10) if centred else ""}{"      SYMMETRY F" if hybrid else "      PARALLEL_GROUP_SIZE -1"}
    &END KPOINTS
    &MGRID
      CUTOFF 600
      REL_CUTOFF 60
    &END MGRID
{poisson}    &QS
      EPS_DEFAULT {eps_default}
      METHOD GPW
    &END QS
    &SCF
      ADDED_MOS {8 if hybrid else -1}
{rpa_scf}      EPS_SCF 1.0E-7
      MAX_SCF 200
      SCF_GUESS ATOMIC
      &MIXING
        ALPHA 0.2
        BETA 0.5
        METHOD BROYDEN_MIXING
        NBROYDEN 8
      &END MIXING
{smear}      &PRINT
        &RESTART OFF
        &END RESTART
      &END PRINT
    &END SCF
    &XC
{xc}
    &END XC
{bands}  &END DFT
{gw}  &SUBSYS
    &CELL
{chr(10).join("      {} {:14.8f} {:14.8f} {:14.8f}".format(v, *r) for v, r in zip("ABC", m["cell"]))}
      PERIODIC {"XY" if layer else "XYZ"}
    &END CELL
    &COORD
{rows(m["atoms"])}
    &END COORD
{kinds}
  &END SUBSYS
&END FORCE_EVAL
"""


for material, methods in METHODS.items():
    for method in methods:
        for n in MESHES[material]:
            for kind in ("o",) if n % 2 else ("s", "g"):
                folder = f"{sys.argv[1]}/{material}_{method}/{kind}{n:02d}"
                os.makedirs(folder, exist_ok=True)
                with open(f"{folder}/run.inp", "w") as f:
                    f.write(make(material, method, n, kind == "g"))
