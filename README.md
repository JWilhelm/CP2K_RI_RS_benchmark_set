# RI-RS benchmark set for hybrid functionals, RPA and GW in CP2K

RI-RS (real-space resolution of the identity) is a method in CP2K for speeding up calculations with hybrid functionals, RPA and GW.
It approximates products of basis functions by their values at a small number of grid points around each atom.

43 short calculations that show whether a pull request makes the RI-RS code of CP2K slower, needs more memory or changes results.
They cover Hartree-Fock exchange (HSE06, PBE0, ADMM), GW, evGW0, static COHSEX and RPA; small cells with k-points and large cells
at the Γ point; energies, forces, stress and a cell optimization; insulators, metals, spin-polarized systems, monolayers and
molecules; pseudopotentials and all-electron; small and large diffuse basis sets.

The measured times add up to 98 minutes on one node with 192 cores, plus program starts and short PBE calculations.

## How to use it

Run the current CP2K master first and then the pull request, on the same machine with the same settings, on one exclusive node:

    export CP2K_DATA_DIR=/path/to/cp2k/data
    ./run_benchmark.sh /path/to/master/cp2k.psmp master
    ./run_benchmark.sh /path/to/pull_request/cp2k.psmp pull_request
    ./compare.py results/master results/pull_request

Only the tests that are relevant for a pull request can be run by adding their names to both `run_benchmark.sh` lines.
`compare.py` then lists the tests that were not run.

* `LAYOUT` sets MPI ranks and OpenMP threads (default `24 8`; `16 8` for 128 cores), `LAUNCH` the MPI start command (default `srun`).
  Every rank needs its own cores.
* The tests run one after the other, because RI-RS chooses its algorithms from the free memory of the node.
* The times were measured on nodes with 730 GB and 1.5 TB. On a node with much less memory some tests may fail or take longer;
  raise the time limit with `TIME_LIMIT` (seconds per calculation, default 1200).
* One run of each version is enough; repeat only the tests that `compare.py` reports.

## When a test fails

* total time more than 3 % and 1 s longer (warning: 1.5 % and 0.5 s),
* a routine with more than 5 % of the time takes more than 5 % and 2 s longer,
* node memory more than 5 % and 2 GB higher,
* a result changed: energy 1e-6 hartree per atom, band edges and band gaps 1.5 meV, forces 1e-5 hartree/bohr, stress 10 bar, cell 0.001 Å,
* a result is missing, the calculation did not finish, or the SCF no longer converges.

The sum of all tests may be at most 1 % and 2 s longer. A faster test does not make up for a slower one.
Another number of SCF steps or another algorithm gives a warning. All limits are at the top of `compare.py`.

## Long calculations

Pull requests that change the three-centre integrals or their forces should also run `tests_long.txt`:

    TIME_LIMIT=14400 ./run_benchmark.sh /path/to/cp2k.psmp master_long $(cat tests_long.txt)

## Known gaps

* Not tested: forces of hybrid functionals with a layer that is periodic only in x and y, functionals that mix long-range and short-range
  exchange (CAM-B3LYP), the automatic choice of `D_LP_COMPUTATION` for HSE06 forces of silicon, real-time BSE with RI-RS,
  hybrid band structures, wires in GW, long molecular dynamics, builds without SPGLIB, GPUs.
* The set has not yet been run in one go; each test was run and timed in a separate job. Whether the limit of 1.5 meV for GW is wide enough
  for two different CP2K versions is not known yet.
* The COHSEX test runs, but the current CP2K master prints a wrong band gap for it (-26 eV; about 8 eV is expected). The cause is being
  investigated. Until then, this test only shows changes of time, memory and results, not whether the energies are right.
* An error that is already in the current CP2K master is not found, because two versions are compared.

## Tests

Measured once with the CP2K version of 23 December 2026 (commit 077fff4928), 24 MPI ranks × 8 OpenMP threads on 192 cores.
The times are only a guide. Hybrid functionals start from PBE orbitals (`start.inp`, not timed); most of them do exactly 3 SCF steps,
so CP2K reports there that the SCF is not converged.
The time of the COHSEX test was measured with `QP_UPDATE`; the test uses `DIAGONAL`.

| Test | Basis set | k-points | Atoms | Time (s) |
|---|---|---|---:|---:|
| HSE06_Si_aug-DZVP_k8 | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 157 |
| HSE06_Si_aug-DZVP_k16 | aug-DZVP-MOLOPT-GTH-tier-1 | 16×16×16 | 2 | 68 |
| HSE06_Si_sheared_aug-DZVP_k5 | aug-DZVP-MOLOPT-GTH-tier-1 | 5×5×5 | 2 | 94 |
| HSE06_Si8_aug-DZVP_k3 | aug-DZVP-MOLOPT-GTH-tier-1 | 3×3×3 | 8 | 178 |
| HSE06_Si_aug-DZVP_k4_numeric | aug-DZVP-MOLOPT-GTH-tier-1 | 4×4×4 | 2 | 131 |
| HSE06_Si_aug-DZVP_k4_cell_opt | aug-DZVP-MOLOPT-GTH-tier-1 | 4×4×4 | 2 | 262 |
| HSE06_Si216_aug-DZVP_Gamma | aug-DZVP-MOLOPT-GTH-tier-1 | Γ point | 216 | 54 |
| HSE06_NaCl_aug-DZVP_k8 | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 79 |
| HSE06_NaCl_aug-DZVP_k8_2_threads | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 100 |
| HSE06_Kr_aug-TZVP_k6 | aug-TZVP-MOLOPT-GTH-tier-2 | 6×6×6 | 1 | 229 |
| HSE06_MoS2_aug-DZVP_k9_numeric | aug-DZVP-MOLOPT-GTH-tier-1 | 9×9×2 | 3 | 38 |
| HSE06_Al_metal_aug-TZVP_k12 | aug-TZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 1 | 398 |
| HSE06_Fe_UKS_TZVP_k8 | TZVP-MOLOPT-PBE0-GTH | 8×8×8 | 1 | 210 |
| PBE0_Si_aug-DZVP_k8_energy | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 33 |
| PBE0_Al_metal_aug-DZVP_k12_full_SCF | aug-DZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 1 | 95 |
| PBE0_ADMM_Si_TZVP_k20 | TZVP-MOLOPT-PBE0-GTH | 20×20×20 | 2 | 58 |
| PBE0_ADMM_MgO_aug-TZVP_k12 | aug-TZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 2 | 32 |
| PBE0_H2O64_TZV2P_Gamma | TZV2P-MOLOPT-GTH | Γ point | 192 | 446 |
| GW_Si_aug-DZVP_k12 | aug-DZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 2 | 75 |
| GW_Si_aug-TZVP_k8 | aug-TZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 240 |
| GW_GaAs_aug-DZVP_k6 | aug-DZVP-MOLOPT-GTH-tier-2 | 6×6×6 | 2 | 47 |
| GW_WSe2_aug-TZVP_k12 | aug-TZVP-MOLOPT-GTH-tier-2 | 12×12 | 3 | 168 |
| GW_MoS2_aug-SZV_k16 | aug-SZV-MOLOPT-GTH-tier-2 | 16×16 | 3 | 23 |
| GW_ZrO2_aug-SZV_k2 | aug-SZV-MOLOPT-GTH-tier-2 | 2×2×2 | 12 | 326 |
| GW_Al_metal_aug-DZVP_k24 | aug-DZVP-MOLOPT-GTH-tier-2 | 24×24×24 | 1 | 73 |
| GW_MgO_all-electron_def2-TZVP_k4 | def2-TZVP-split-20 | 4×4×4 | 2 | 86 |
| GW_ZnO_all-electron_def2-TZVP_k4 | def2-TZVP-split-20 | 4×4×4 | 2 | 71 |
| GW_MoS2_4x4_aug-SZV_Gamma | aug-SZV-MOLOPT-GTH-tier-2 | Γ point | 48 | 44 |
| GW_pentacene_all-electron_aug-cc-pVTZ | aug-cc-pVTZ | molecule | 36 | 163 |
| evGW0_Si_aug-DZVP_k9 | aug-DZVP-MOLOPT-GTH-tier-1 | 9×9×9 | 2 | 72 |
| COHSEX_hBN_aug-DZVP_Gamma | aug-DZVP-MOLOPT-GTH-tier-1 | Γ point | 72 | 42 |
| RPA_Si_ccGRB-Q_k8 | ccGRB-Q | 8×8×8 | 2 | 63 |
| RPA_Al_metal_ccGRB-Q_k8 | ccGRB-Q | 8×8×8 | 1 | 130 |
| RPA_H2O64_DZVP_Gamma | DZVP-MOLOPT-SR-GTH | Γ point | 192 | 72 |
| RPA_H2O16_cluster_all-electron_def2-TZVP | Ahlrichs-def2-TZVP | molecule | 48 | 37 |
| RPA_forces_Si_ccGRB-T_k6 | ccGRB-T | 6×6×6 | 2 | 143 |
| RPA_forces_Si_ccGRB-D_k4_numeric | ccGRB-D | 4×4×4 | 2 | 31 |
| RPA_forces_Al_metal_ccGRB-T_k10 | ccGRB-T | 10×10×10 | 1 | 130 |
| RPA_forces_Mg_metal_QZ-RPA_k4 | QZ-RPA | 4×4×3 | 2 | 433 |
| RPA_forces_Li_UKS_metal_QZ-RPA_k8 | QZ-RPA-AE | 8×8×8 | 1 | 517 |
| RPA_forces_LiH_all-electron_def2-TZVP_k4 | def2-TZVP-split-20 | 4×4×4 | 2 | 120 |
| RPA_forces_hBN_ccGRB-Q_k12 | ccGRB-Q | 12×12 | 2 | 97 |
| RPA_forces_polyacetylene_ccGRB-Q_k16 | ccGRB-Q | 16 | 4 | 40 |

| Long calculation | Basis set | k-points | Atoms | Time (s) |
|---|---|---|---:|---:|
| HSE06_GaAs_aug-TZVP_k8 | aug-TZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | more than 1500 |
| HSE06_MgO_aug-DZVP_k8 | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 1043 |
| HSE06_WSe2_aug-TZVP_k6_auto | aug-TZVP-MOLOPT-GTH-tier-2 | 6×6×2 | 3 | 804 |
| RPA_forces_Si_QZ-RPA_k3 | QZ-RPA | 3×3×3 | 2 | 842 |
| GW_AlN_aug-DZVP_k4 | aug-DZVP-MOLOPT-GTH-tier-2 | 4×4×3 | 4 | 569 |
