# RI-RS benchmark set for hybrid functionals, RPA and GW in CP2K

RI-RS (real-space resolution of the identity) is a method in CP2K for speeding up calculations with hybrid functionals, RPA and GW.
It approximates products of basis functions by their values at a small number of grid points around each atom.

87 short calculations that show whether a pull request makes the RI-RS code of CP2K slower, needs more memory or changes results.
They cover Hartree-Fock exchange (HSE06, PBE0, ωB97X-D, ADMM), GW, evGW0, static COHSEX, RPA and the Bethe-Salpeter equation; small cells with k-points and large cells
at the Γ point; energies, band structures, forces, stress, a cell optimization and molecular dynamics; insulators, metals, spin-polarized systems, monolayers, a chain and
molecules; pseudopotentials and all-electron; small and large diffuse basis sets.

The twelve crystals of the tests with `by_Growl` in the name were suggested by [@Growl1234](https://github.com/Growl1234). For quick tests on a PC, see also
the original calculations: https://github.com/Growl1234/cp2k-hfx-kp-rirs-test.

The measured times of the 43 tests that the set had on 23 December 2026 add up to 98 minutes on one node with 192 cores. The twelve tests `by_Growl` add
24 minutes on 64 cores, the 16 tests with other k-meshes 59 minutes on 16 cores, and the 13 tests of the table before the long calculations 28 minutes on 16 cores. Program starts and short PBE calculations come on top.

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

## Large tests (large computation time)

**These tests are not part of the 87 tests and do not have to be run for every pull request.** Their names start with `LARGE_`, and they are listed in `tests_large_computation_time.txt`.
Run them if a pull request changes the RI-RS code for calculations without k-points or its parallelization: slow communication between the MPI ranks shows only for large molecules on several nodes.

Run them inside a job with four exclusive nodes, with four times as many MPI ranks as on one node (here for nodes with 128 cores):

    export LAYOUT="64 8"
    ./run_benchmark.sh /path/to/master/cp2k.psmp master_large $(cat tests_large_computation_time.txt)
    ./run_benchmark.sh /path/to/pull_request/cp2k.psmp pull_request_large $(cat tests_large_computation_time.txt)
    ./compare.py results/master_large results/pull_request_large

On one node use the normal `LAYOUT`, other names for the runs and `TIME_LIMIT=3600`.

| Large test | Basis set | Atoms | Time on 1 node (s) | Time on 4 nodes (s) |
|---|---|---:|---:|---:|
| LARGE_PBE0_Si110H90_TZVP | TZVP-MOLOPT-PBE0-GTH | 200 | 274 | 179 |
| LARGE_PBE0_Si244H144_TZVP | TZVP-MOLOPT-PBE0-GTH | 388 | 1672 | 781 |

Both are silicon nanocrystals; they do six SCF steps and do not converge. The times were measured with the CP2K master of 30 December 2026 and pull request https://github.com/cp2k/cp2k/pull/7486,
16 MPI ranks × 8 OpenMP threads per node (AMD EPYC 7763, 128 cores). On several nodes, `run_benchmark.sh` measures the memory of the first node only.
Compare only runs with the same number of nodes: the total energy of one CP2K version differed by about 4e-6 hartree per atom between one and four nodes.

## Quick tests for daily use

`tests_quick.txt` lists 10 of these tests for frequent checks while you are changing the code. They take about 31 minutes per CP2K version on 16 cores and
used at most 18 GB of memory in our runs. The idea and part of the list are from [@Stardust0831](https://github.com/Stardust0831).

    export LAYOUT="4 4"
    ./run_benchmark.sh /path/to/master/cp2k.psmp master_quick $(cat tests_quick.txt)
    ./run_benchmark.sh /path/to/pull_request/cp2k.psmp pull_request_quick $(cat tests_quick.txt)
    ./compare.py results/master_quick results/pull_request_quick

| Quick test | What it covers | Time on 16 cores (s) | Memory (GB) |
|---|---|---:|---:|
| HSE06_NaCl_sheared_DZVP_k4 | Hartree-Fock exchange without ADMM, analytic integrals, no symmetry; forces and stress | 61 | 3 |
| PBE0_ADMM_Si_TZVP_k20 | ADMM with many k-points; forces and stress | 105 | 18 |
| PBE0_ADMM_MgO_aug-TZVP_k12 | ADMM with a large diffuse basis set, analytic integrals; forces and stress | 164 | 13 |
| HSE06_ADMM_MnO2_UKS_DZVP_k10_by_Growl_10 | ADMM, spin-polarized; forces and stress | 81 | 16 |
| PBE0_Si_aug-DZVP_k8_energy | three-centre integrals on a real-space grid (numeric), energy | 359 | 10 |
| GW_MoS2_aug-SZV_k16 | GW of a monolayer with k-points | 189 | 12 |
| GW_Al_metal_aug-DZVP_k12 | GW of a metal with many k-points | 161 | 9 |
| GW_MoS2_3x3_aug-SZV_Gamma | GW without k-points | 210 | 6 |
| RPA_forces_polyacetylene_ccGRB-Q_k16 | RPA with a large basis set; forces | 202 | 9 |
| RPA_forces_Si_ccGRB-D_k4_numeric | RPA, integrals on a real-space grid (numeric); forces and stress | 357 | 6 |

The times are for 4 MPI ranks × 4 OpenMP threads on AMD EPYC 7763 and the CP2K version of 23 December 2026, without the short PBE calculations before the hybrid functionals.

* **The quick tests do not replace the full set.** Run all of `tests.txt` before you open a pull request.
* Not covered by the quick tests: all-electron calculations, analytic forces of hybrid functionals with a diffuse basis set and without ADMM, numeric forces
  of hybrid functionals (the main routine is the same as in `RPA_forces_Si_ccGRB-D_k4_numeric`), hybrid functionals and RPA without k-points, RPA of metals, evGW0,
  static COHSEX, molecules, cell optimizations, and slowdowns that appear only for large cells or on many cores. The full set has tests for all these calculations.
* On a node that you share with other jobs, times can vary by more than the limits of `compare.py`: the same CP2K version needed 31 and 39 minutes for the
  quick tests at different load of our node, and single tests up to 58 % longer. Repeat a test that is reported as slower a few
  times, with the current CP2K master and your version in turn, before you look for the cause. Every repetition needs its own name:
  `./compare.py results/master_quick,results/master_quick_2 results/pull_request_quick,results/pull_request_quick_2`.
  If `compare.py` prints "other algorithm, times not comparable", it names the setting that changed. If your code does not change this setting, the free memory of the node was different:
  run this test again with both versions.

## TDDFT tests

`tests_tddft.txt` lists three tests that calculate excitation energies with time-dependent density functional theory (TDDFT) and the iterative Davidson solver. They solve the full
TDDFT equations, without the Tamm-Dancoff approximation (`TAMM_DANCOFF .FALSE.` in the section `&TDDFPT`). RI-RS is used for the exact exchange.

Both versions of CP2K that are compared need the keyword `TAMM_DANCOFF` and RI-RS exchange in TDDFT. The CP2K master of 29 December 2026 does not have them yet; they come with pull request https://github.com/cp2k/cp2k/pull/7540.

    ./run_benchmark.sh /path/to/reference/cp2k.psmp reference_tddft $(cat tests_tddft.txt)
    ./run_benchmark.sh /path/to/pull_request/cp2k.psmp pull_request_tddft $(cat tests_tddft.txt)
    ./compare.py results/reference_tddft results/pull_request_tddft

| TDDFT test | What it covers | Basis set | Atoms | Excitations | Time on 16 cores (s) | Memory of all ranks (GB) |
|---|---|---|---:|---:|---:|---:|
| TDDFT_PBE0_rubrene_TZVP | molecule | TZVP-MOLOPT-PBE0-GTH | 70 | 10 | 512 | 14 |
| TDDFT_PBE0_rubrene_cation_UKS_TZVP | spin-polarized molecule | TZVP-MOLOPT-PBE0-GTH | 70 | 10 | 923 | 18 |
| TDDFT_HSE06_ADMM_H2O64_TZVP_Gamma | periodic cell at the Γ point, auxiliary density matrix method (ADMM) | TZVP-MOLOPT-PBE0-GTH | 192 | 4 | 334 | 18 |

Times and memory were measured with 4 MPI ranks × 4 OpenMP threads (`LAYOUT="4 4"`) on a shared node, so they are only a guide.
`compare.py` reports a failure if an excitation energy changes by more than 1 meV or if the Davidson solver no longer converges.

## When a test fails

* total time more than 3 % and 1 s longer (warning: 1.5 % and 0.5 s),
* a routine with more than 5 % of the time takes more than 5 % and 2 s longer,
* memory of the calculation more than 5 % and 2 GB higher,
* a result changed: energy 1e-6 hartree per atom, band energies, band edges and band gaps 1.5 meV, excitation energies 1 meV, forces 1e-5 hartree/bohr, stress 10 bar, cell 0.001 Å,
* a result is missing, the calculation did not finish, or the SCF no longer converges.

The sum of all tests may be at most 1 % and 2 s longer. A faster test does not make up for a slower one.
Another number of SCF steps or another algorithm gives a warning. All limits are at the top of `compare.py`.

Depending on the CP2K build and the MPI library, two runs of the same version can give slightly different results. The RI-RS grid is optimized, and rounding differences lead to a
slightly different grid. On one of our two machines almost all energies of repeated runs were the same up to 1e-9 hartree per atom; on the other one (another build, 4 MPI ranks) they differed
by up to 3e-6 hartree per atom, 7e-5 hartree/bohr and 560 bar. If a result changed only a little, run the reference twice (`results/master,results/master_2`): `compare.py` then allows
five times the difference between the two reference runs.

## Long calculations

Pull requests that change the three-centre integrals or their forces should also run `tests_long.txt`:

    TIME_LIMIT=14400 ./run_benchmark.sh /path/to/cp2k.psmp master_long $(cat tests_long.txt)

## Odd, even and Γ-centred k-meshes

Most tests use even k-meshes without `GAMMA_CENTERED`; these meshes do not contain the Γ point. The code treats odd meshes and even meshes with `GAMMA_CENTERED` differently in some places,
so 16 tests repeat calculations of the set on such meshes (names with `k7`, `k9`, ... or `GAMMA_CENTERED`). They were suggested by [@he-zilong](https://github.com/he-zilong).

How fast band gaps and energies converge on the three kinds of meshes is shown in [`k_mesh_convergence`](k_mesh_convergence) for Si, MgO, Al and an hBN monolayer. These calculations are not part of
the tests above. In short: G₀W₀ band gaps of Si and MgO converge faster on meshes that contain Γ; RPA correlation energies of the crystals are better on coarse even meshes without Γ.

[![G0W0 band gap of Si and MgO at the Gamma point against the k-mesh](k_mesh_convergence/g0w0_gap_at_gamma.png)](k_mesh_convergence)

## Known gaps

* Not tested: stress of hybrid functionals for monolayers, the Bethe-Salpeter equation for crystals, long molecular dynamics, builds without SPGLIB. GW with k-points for systems that are
  periodic in one direction is not available in CP2K; the test for polyacetylene uses the Γ point.
* GW with k-points after a calculation with a hybrid functional and RI-RS (e.g. G₀W₀<span>@</span>PBE0) stops with a segmentation fault in the CP2K master of 29 December 2026. The open pull request
  https://github.com/cp2k/cp2k/pull/7479 fixes this; a test follows when it is merged.
* GPUs: Stardust0831 ran 43 of the tests on four V100 GPUs with a time limit of 1800 s; 26 finished. Outputs and times: https://github.com/Stardust0831/CP2K_RI_RS_benchmark_set_4xV100.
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
The time of the pentacene test was measured with `EPS_SCF 1.0E-7`; the test uses `1.0E-6`, because rounding noise made the number of SCF steps random (126 to 289 steps
for the same result).
The polyacetylene test sets `LMAX 5` in `&AUTO_RI`. Without it, CP2K takes RI functions up to l = 6 for carbon if libint of the build allows it. With them, the grid of this
test (`RS_AO_RATIO 16`) and the default `REGULARIZATION_RI`, the RPA correlation energy was wrong (-0.63 to -0.73 instead of -0.55 hartree), and two runs of the same CP2K version differed by up to 5 meV.
With `LMAX 5` it is -0.5544 hartree with both of our builds, and repeated runs agree to 5e-7 hartree per atom.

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
| HSE06_NaCl_sheared_DZVP_k4 | DZVP-MOLOPT-SR-GTH | 4×4×4 | 2 | see quick tests |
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
| GW_Al_metal_aug-DZVP_k12 | aug-DZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 1 | 19 |
| GW_Al_metal_aug-DZVP_k24 | aug-DZVP-MOLOPT-GTH-tier-2 | 24×24×24 | 1 | 73 |
| GW_MgO_all-electron_def2-TZVP_k4 | def2-TZVP-split-20 | 4×4×4 | 2 | 86 |
| GW_ZnO_all-electron_def2-TZVP_k4 | def2-TZVP-split-20 | 4×4×4 | 2 | 71 |
| GW_MoS2_3x3_aug-SZV_Gamma | aug-SZV-MOLOPT-GTH-tier-2 | Γ point | 27 | see quick tests |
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

Tests with the crystals of Growl1234, all with ADMM (auxiliary basis set admm-dzp), forces and stress. Measured with the same CP2K version, but with
8 MPI ranks × 8 OpenMP threads on 64 cores of another machine (AMD EPYC 7763), so the times cannot be compared with the table above.

| Test by Growl | Basis set | k-points | Atoms | Time on 64 cores (s) |
|---|---|---|---:|---:|
| PBE0_ADMM_C_DZVP_k16_by_Growl_1 | DZVP-MOLOPT-SR-GTH | 16×16×16 | 2 | 61 |
| PBE0_ADMM_Si_DZVP_k16_by_Growl_2 | DZVP-MOLOPT-SR-GTH | 16×16×16 | 2 | 30 |
| PBE0_ADMM_Li_metal_TZVP_k16_by_Growl_3 | TZVP-MOLOPT-PBE0-GTH | 16×16×16 | 2 | 49 |
| PBE0_ADMM_NaCl_TZVP_k8_by_Growl_4 | TZVP-MOLOPT-PBE0-GTH | 8×8×8 | 8 | 55 |
| wB97X-D_ADMM_CO2_DZVP_k6_by_Growl_5 | DZVP-MOLOPT-SR-GTH | 6×6×6 | 12 | 27 |
| PBE0_ADMM_CaSO4_DZVP_k5_by_Growl_6 | DZVP-MOLOPT-SR-GTH | 5×5×5 | 18 | 71 |
| HSE06_ADMM_TiO2_TZVP_k8_by_Growl_7 | TZVP-MOLOPT-PBE0-GTH | 8×8×3 | 12 | 170 |
| HSE06_ADMM_ZnO_DZVP_k12_by_Growl_8 | DZVP-MOLOPT-SR-GTH | 12×12×8 | 4 | 66 |
| HSE06_ADMM_NiO_UKS_DZVP_k8_by_Growl_9 | DZVP-MOLOPT-SR-GTH | 8×8×8 | 4 | 100 |
| HSE06_ADMM_MnO2_UKS_DZVP_k10_by_Growl_10 | DZVP-MOLOPT-SR-GTH | 10×10×8 | 3 | 39 |
| HSE06_ADMM_NaMnO2_UKS_DZVP_k10_by_Growl_11 | DZVP-MOLOPT-SR-GTH | 10×10×3 | 8 | 147 |
| HSE06_ADMM_NaLi0.33Mn0.67O2_UKS_TZVP_k4_by_Growl_12 | TZVP-MOLOPT-PBE0-GTH | 4×4×3 | 24 | 640 |

Tests with odd k-meshes and with even k-meshes and `GAMMA_CENTERED`. Measured with the CP2K master of 29 December 2026 with 4 MPI ranks × 4 OpenMP threads on a shared
node, so the times are only a guide and cannot be compared with the tables above.

| Test | Basis set | k-points | Atoms | Time on 16 cores (s) | Memory (GB) |
|---|---|---|---:|---:|---:|
| GW_Si_aug-DZVP_k7 | aug-DZVP-MOLOPT-GTH-tier-2 | 7×7×7 | 2 | 131 | 9 |
| GW_Si_aug-DZVP_k8_GAMMA_CENTERED | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 160 | 12 |
| GW_MoS2_aug-SZV_k9 | aug-SZV-MOLOPT-GTH-tier-2 | 9×9 | 3 | 55 | 6 |
| GW_MoS2_aug-SZV_k16_GAMMA_CENTERED | aug-SZV-MOLOPT-GTH-tier-2 | 16×16 | 3 | 107 | 12 |
| GW_Al_metal_aug-DZVP_k13 | aug-DZVP-MOLOPT-GTH-tier-2 | 13×13×13 | 1 | 107 | 12 |
| GW_Al_metal_aug-DZVP_k12_GAMMA_CENTERED | aug-DZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 1 | 90 | 11 |
| RPA_Si_ccGRB-Q_k7 | ccGRB-Q | 7×7×7 | 2 | 385 | 21 |
| RPA_Si_ccGRB-Q_k8_GAMMA_CENTERED | ccGRB-Q | 8×8×8 | 2 | 392 | 24 |
| RPA_forces_Si_ccGRB-T_k5 | ccGRB-T | 5×5×5 | 2 | 471 | 27 |
| RPA_forces_Si_ccGRB-T_k6_GAMMA_CENTERED | ccGRB-T | 6×6×6 | 2 | 471 | 29 |
| RPA_forces_hBN_ccGRB-Q_k9 | ccGRB-Q | 9×9 | 2 | 424 | 19 |
| RPA_forces_hBN_ccGRB-Q_k12_GAMMA_CENTERED | ccGRB-Q | 12×12 | 2 | 427 | 25 |
| PBE0_ADMM_MgO_aug-TZVP_k11 | aug-TZVP-MOLOPT-GTH-tier-2 | 11×11×11 | 2 | 72 | 13 |
| PBE0_ADMM_MgO_aug-TZVP_k12_GAMMA_CENTERED | aug-TZVP-MOLOPT-GTH-tier-2 | 12×12×12 | 2 | 79 | 15 |
| HSE06_ADMM_ZnO_DZVP_k9 | DZVP-MOLOPT-SR-GTH | 9×9×5 | 4 | 69 | 20 |
| HSE06_ADMM_ZnO_DZVP_k12_GAMMA_CENTERED | DZVP-MOLOPT-SR-GTH | 12×12×8 | 4 | 80 | 27 |

Further tests, measured in the same way as the table before. In the tests for
forces of monolayers and in `HSE06_ADMM_MD_NaCl_DZVP_k4` one atom is displaced, so that the forces are not zero by symmetry. The Bethe-Salpeter tests use the linearized real-time equation of CP2K
with G₀W₀<span>@</span>PBE energies and print the excitation energies of benzene. `compare.py` compares the 20 lowest ones: two runs of the same CP2K version agreed for them, while energies above 10 eV differed by up to 55 meV.

| Test | What it covers | Basis set | k-points | Atoms | Time on 16 cores (s) | Memory (GB) |
|---|---|---|---|---:|---:|---:|
| HSE06_forces_hBN_layer_aug-DZVP_k12 | forces of a monolayer | aug-DZVP-MOLOPT-GTH-tier-1 | 12×12 | 2 | 149 | 4 |
| HSE06_forces_MoS2_layer_aug-DZVP_k6 | forces of a monolayer | aug-DZVP-MOLOPT-GTH-tier-1 | 6×6 | 3 | 371 | 6 |
| PBE0_ADMM_forces_hBN_layer_TZVP_k30 | forces of a monolayer, ADMM | TZVP-MOLOPT-PBE0-GTH, admm-dzp | 30×30 | 2 | 14 | 4 |
| HSE06_ADMM_forces_MoS2_layer_TZVP_k18 | forces of a monolayer, ADMM | TZVP-MOLOPT-PBE0-GTH, admm-dzp | 18×18 | 3 | 30 | 6 |
| HSE06_forces_Si_aug-DZVP_k5_auto | forces and stress, `D_LP_COMPUTATION` chosen by CP2K | aug-DZVP-MOLOPT-GTH-tier-1 | 5×5×5 | 2 | 273 | 8 |
| HSE06_bands_Si_aug-DZVP_k6 | band structure | aug-DZVP-MOLOPT-GTH-tier-2 | 6×6×6 | 2 | 179 | 9 |
| HSE06_ADMM_bands_GaAs_TZVP_k8 | band structure, ADMM | TZVP-MOLOPT-PBE0-GTH, admm-dzp | 8×8×8 | 2 | 34 | 5 |
| HSE06_ADMM_bands_MoS2_layer_TZVP_k12 | band structure of a monolayer, ADMM | TZVP-MOLOPT-PBE0-GTH, admm-dzp | 12×12 | 3 | 16 | 4 |
| HSE06_ADMM_MD_NaCl_DZVP_k4 | molecular dynamics, 5 steps, ADMM | DZVP-MOLOPT-PBE0-GTH, admm-dzp | 4×4×4 | 2 | 134 | 5 |
| GW_polyacetylene_8x_aug-DZVP_Gamma | GW of a chain that is periodic in one direction | aug-DZVP-MOLOPT-GTH-tier-2 | Γ point | 32 | 65 | 14 |
| GW_NiO_UKS_DZVP_k4 | GW, spin-polarized (antiferromagnetic) | DZVP-MOLOPT-SR-GTH | 4×4×4 | 4 | 260 | 8 |
| RTBSE_benzene_TDA_aug-DZVP | excitation energies from the Bethe-Salpeter equation, Tamm-Dancoff approximation | aug-DZVP-MOLOPT-GTH-tier-2 | molecule | 12 | 70 | 7 |
| RTBSE_benzene_aug-DZVP | the same without the Tamm-Dancoff approximation | aug-DZVP-MOLOPT-GTH-tier-2 | molecule | 12 | 96 | 7 |

| Long calculation | Basis set | k-points | Atoms | Time (s) |
|---|---|---|---:|---:|
| HSE06_GaAs_aug-TZVP_k8 | aug-TZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | more than 1500 |
| HSE06_MgO_aug-DZVP_k8 | aug-DZVP-MOLOPT-GTH-tier-2 | 8×8×8 | 2 | 1043 |
| HSE06_WSe2_aug-TZVP_k6_auto | aug-TZVP-MOLOPT-GTH-tier-2 | 6×6×2 | 3 | 804 |
| RPA_forces_Si_QZ-RPA_k3 | QZ-RPA | 3×3×3 | 2 | 842 |
| GW_AlN_aug-DZVP_k4 | aug-DZVP-MOLOPT-GTH-tier-2 | 4×4×3 | 4 | 569 |
