# Convergence with the k-mesh: odd, even and Γ-centred meshes

218 calculations with the CP2K master of 29 December 2026 for Si, MgO, Al and a monolayer of hexagonal boron nitride (hBN, periodic in x and y). They show how energies and band gaps
converge from few to many k-points on three kinds of meshes. He-zilong suggested them in the [discussion](https://github.com/cp2k/cp2k/discussions/7367).

| Mesh | Input | Contains Γ |
|---|---|---|
| odd *N* | `SCHEME MONKHORST-PACK 5 5 5` | yes |
| even *N*, without `GAMMA_CENTERED` | `SCHEME MONKHORST-PACK 6 6 6` | no, shifted by half a mesh step |
| even *N*, `GAMMA_CENTERED` | `SCHEME MONKHORST-PACK 6 6 6` and `GAMMA_CENTERED T` | yes |

## Results

The three kinds of meshes approach each other when the mesh gets denser, but at different speed:

* **G₀W₀ band gaps of Si and MgO: use a mesh that contains Γ** (odd, or even with `GAMMA_CENTERED`). On the 4×4×4 mesh with `GAMMA_CENTERED`, the smallest gaps are within 15 meV of the densest mesh; without it they are about 200 meV too small.
* **PBE0 and HSE06 band gaps of Si and MgO:** meshes with Γ are also better for PBE0, but less clearly. For HSE06 all kinds of meshes agree within 4 meV from 8×8×8 on.
* **RPA correlation energies of the three crystals and HSE06 total energies of Si and Al: on coarse meshes (4×4×4 and 6×6×6), even meshes without Γ are closer to the dense meshes**, for Al by far. For the total energy of MgO no kind of mesh is clearly better.
* **hBN monolayer:** the PBE0 and HSE06 gaps are within 4 meV of the densest mesh from 8×8 on, for all kinds of meshes. From 6×6 on, the G₀W₀ gap is better on even meshes with `GAMMA_CENTERED` than on even meshes without it.

The best mesh for band gaps is therefore not the best one for energies: check the convergence of the quantity you need.

### Band gap at the Γ point

![G0W0 band gap of Si and MgO at the Gamma point](g0w0_gap_at_gamma.png)

Γ does not have to be a point of the mesh: CP2K calculates the energies at Γ and along the band path from the matrices in real space.
The PBE0 and HSE06 gaps at Γ and those of hBN are in `results.csv` (column `gap_at_gamma_eV`).

### Smallest band gap of crystals

Smallest gap between all points of the band path Γ–X–L.

![Band gaps of Si and MgO](band_gaps_crystals.png)

### Energies of crystals

![Energies of Si and MgO](energies_crystals.png)

Meshes with *N* = 2 and 3 are not shown because their energies are too far off (up to 2.6 eV per atom); they are in `results.csv`. The RPA correlation energies on the two 10×10×10 meshes still differ by 5 meV (Si) and 1 meV (MgO) per atom.

### Aluminium

![Energies of Al](energies_metal.png)

The RPA correlation energies on the two 20×20×20 meshes still differ by 14 meV per atom.

### hBN monolayer

![Band gaps and energies of the hBN monolayer](monolayer.png)

The G₀W₀ gaps on the two 12×12 meshes still differ by 22 meV.

## Settings

* Small basis sets, because only the k-mesh is tested: DZVP-MOLOPT-SR-GTH (PBE0, HSE06), aug-SZV-MOLOPT-GTH-tier-2 (G₀W₀@PBE), ccGRB-D (RPA). The band gaps are therefore not converged with the basis set.
* Exact exchange and RPA always use RI-RS; the SCF is converged to `EPS_SCF 1.0E-7`.
* RPA stops with an error message on even meshes with fewer than 4 k-points per direction. This concerns the four RPA calculations of Si and MgO on 2×2×2 meshes; the other 214 calculations finished.

## Files

* `results.csv`: energies, band gaps and run times (4 MPI ranks × 2 OpenMP threads) of all calculations
* `runs.tar.xz`: inputs and outputs. The folders are called `o05` (odd), `s06` (even, without `GAMMA_CENTERED`) and `g06` (even, `GAMMA_CENTERED`).
* `make_inputs.py`, `collect.py`, `figures.py`: write the inputs, `results.csv` and the figures
