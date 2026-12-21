# Papyrus Profile Transport

Reconstruct a marked gap or extend a papyrus surface from trusted neighboring vertices. The CPU solver estimates relative motion between CT intensity profiles, integrates the shifts and can regularize the mesh spacing. Input and output are TIFXYZ directories. The volume reader only opens local Zarr chunks touched by the requested samples.

**New cross-scroll test.** On PHerc1447 the wide solver scored **63.00/100** versus **34.31** for thin plate, averaged over four regions traced from four directions. It lost one comparison by 47.72 points. The reference is a public community mesh. Read [the cross-scroll report](CrossScroll.md) and [all 80 measurements](cross_scroll_native.csv). The images below include the failure on K.

![PHerc1447, all four regions traced from the left](cross_scroll_edge_3.png)

On six reserved PHerc0211 regions traced from four sides, projected single pass scored **64.94/100** against **46.35** for thin plate. The wider alternative scored **66.87** with lower scores than thin plate in three directions. The regions are small, share a reference sheet and have no operator timing. The automatic fault detector remains experimental. Read [Findings.md](Findings.md) for all comparisons and limitations.

![Three reserved regions, each with CT surface and XY section](phase3_reserved.png)

All four starting directions have paired CT surface and XY images. View [top](directions_edge_0.png), [right](directions_edge_1.png), [bottom](directions_edge_2.png), [left](directions_edge_3.png), [120 trial rows](directions_all_trials.csv), [earlier extensions](phase2_extensions.png), [simulated guidance](phase2_guidance.png) and [two-scroll baseline](results_comparison.png). Orange denotes prediction and cyan the reference in XY.

## Quick start on Apple silicon

Tested on an eight-core M3 with 24 GB of memory and Python 3.10. Use a new output path for every run. No CUDA, GPU weights or cloud service required. Python dependencies are pinned. Run from the repository root. Extract benchmarks.zip once to restore the benchmark fixtures, test meshes and result folders. All solver source is visible in this repository.

```sh
python3.10 -m zipfile -e benchmarks.zip .
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python fetch.py data --demo
python demo.py my_demo
python -m unittest -v
```

The demo requires 16 MiB of local CT data. The fetch command checks local files and downloads any missing ones. Substitute `python fetch.py data --demo --offline` to prohibit requests. The demo creates a wide single-pass mesh, an adaptive draft, a requests CSV and a local reviewer. It verifies the four-pass result against the stored benchmark. Open the bundled ReviewB.html directly to inspect B without Python. For a new scan, generate a fresh review.

## Correcting a marked area

```sh
python cli.py phase3/B_input.tifxyz data/ct211/0 wide.tifxyz --area phase3/B_area.png --wide
python cli.py phase3/B_input.tifxyz data/ct211/0 draft.tifxyz --area phase3/B_area.png --adaptive --suggest requests.csv --policy distance
python review.py draft.tifxyz data/ct211/0 requests.csv review.html
```

Open review.html in a local browser. Look for the same physical layer in both oblique CT planes. Click the height at the central line or use the slider. Confirm reliable offsets only. Skip ambiguous locations. Export the measured CSV before closing. Move that CSV to the project directory or pass its actual path in the following command.

```sh
python cli.py phase3/B_input.tifxyz data/ct211/0 corrected.tifxyz --area phase3/B_area.png --adaptive --points measured.csv
```

The reviewer places points up to 15 voxels along a smoothed normal. It cannot move them tangentially. The solver checks the exported draft and offsets before accepting a review. An incorrect hard anchor can spread error. Inspect the saved patch against CT slices before merging. A plain CSV with zero-based row,col and measured level-0 x,y,z is also supported, with blank XYZ rows ignored. Plain CSV bypasses the reviewer consistency check. The seven-point policy can use distance or disagreement. Neither is always superior.

The default is one pass. Use `--project` to smooth and constrain edge lengths or `--wide` to combine projection with longer profiles. The four-update `--adaptive` option can help larger extensions but often degrades small ones. `--suggest` uses an adaptive draft. The example data covers B only. Missing blocks raise an error. New clicks may require more coverage.

White area pixels identify target vertices. The optional `--known` mask restricts trusted positions. Otherwise every valid point outside the target is trusted. The target must touch trusted vertices in each connected component. Use a collar with trusted edges along both grid axes for projected variants. Input XYZ must match the chosen CT level. Only x.tif, y.tif, z.tif and updated meta.json are written. Additional channels are omitted. Each invocation creates a separate destination. This is a command-line prototype without a native VC3D plug-in.

Use local unsharded, C-order, ZYX Zarr v2 blocks. The tested path is uncompressed. Optional compressed reads require zarr 2.x and remain unvalidated. The reader limits a slab to 128 MiB and the marked solve to 16,384 target vertices. Crop very large meshes beforehand. `--scan` instead of masks inspects complete 12 × 12 cores with context, exports edits.png, checked.png and review.png, and skips missing or invalid tiles. `--auto` targets small enclosed jumps only. Both automatic modes can miss errors.

## Reproduce every experiment

```sh
python fetch.py data
sh reproduce.sh replication
# Optional JavaScript checks with Node.js
node test_review.js
```

The manifest pins 363 files totaling about 592 MiB. No complete scroll is needed. Inputs were acquired via the official data browser and public repository. Offline verification was tested. Automated network retrieval of every object remains untested from this restricted shell. The verifier compares non-timing JSON exactly, valid masks exactly and vertex coordinates within 0.001 voxel. Other numerical libraries may differ. Timing is local. The replay adds all new figures and outputs to the chosen folder. Use a fresh directory.

See [data terms and attribution](DATA.md), [MIT code license](LICENSE), [experiment log](EXPERIMENTS.md), [original technical review](REPORT.md), [first protocol](PROTOCOL.md), [second protocol](PLAN2.md), [directional protocol](PLAN3.md) and [operator trial](OperatorTrial.md). See the [cross-scroll protocol](PLAN4.md) for the newest comparison. No independent adoption or prize is claimed.

## Scope and review

The experiments test local geometry. They do not establish a reliable detector for naturally occurring sheet switches, a reduction in human work, or new readable text. The reviewer has automated export and solver tests. Its browser interface still needs visual and operator testing. See [OperatorTrial.md](OperatorTrial.md) for a proposed blinded study.

Development used AI assistance for programming, experiments and documentation. The software is distributed under MIT with separate [upstream notices](UPSTREAM_LICENSE.txt). The credited data and derived images and meshes are CC BY-NC 4.0.
