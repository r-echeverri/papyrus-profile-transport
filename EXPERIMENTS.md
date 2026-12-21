# Experiment log • 20 December 2026

The research question is whether a CPU pass using adjacent CT profiles can keep the reconstruction on the target layer. All development variants ran on PHerc0139 w059 L2 using 1,600 withheld cells.

| Experiment and hypothesis | Change | Score / 100 | Flagged | 95% bend | Decision |
|---|---|---:|---:|---:|---|
| E0. Boundary curvature suffices | Upstream thin plate | 74.24 | 220 | 5.1° | Too smooth across the distorted interior. Retain as initialization. |
| E1. A local bright ridge identifies the layer | Maximum intensity in ±6 voxels | 75.62 | 260 | 113.4° | Reject. Independent snapping makes discontinuous choices. |
| E2. Relative motion is more informative | Integrate symmetric neighboring CT correlations | 91.89 | 1 | 38.1° | Retain as an ablation. Highest continuous development score, rough surface. |
| E3. Suppress outliers | Four residual reweighting passes | 91.53 | 4 | 39.0° | Reject. The residual filter increased flags. |
| E4. A narrower second pass helps | Recenter 19-sample profiles on first solution | 91.02 | 16 | 51.1° | Reject. More local variation and reduced coverage. |
| E5. Suppress rapidly varying displacement | Add squared grid Laplacian with weight 0.12 | 91.82 | 0 | 19.0° | Select. Lower mean distance than E6 and no flags. |
| E6. Inconsistent loop sums identify unreliable edges | Attenuate edge weight by incident circulation | 91.76 | 0 | 17.7° | Retain only as an ablation. Slightly smoother, slightly worse mean distance. |

Early screening used the upstream densified nearest-point approximation. E0, E1, E2 and E3 then scored 73.55, 69.10, 89.92 and 89.45. The approximate E0 failed to reproduce the published result. Porting the benchmark triangle search to NumPy restored the published E0 score on all four real cases. The table uses that calculation throughout.

**E7. Spatial holdout.** Freeze E5 and evaluate the PHerc0139 w056 L1 extension. It reached 97.79 against 48.15 for E0. The eligible area came from a published benchmark. The test excludes target coordinates, and one extension cannot establish a general effect.

**E8. Fault localization.** The initial long-edge detector was expected to find enclosed jumps. Both small island tests failed the area cap, and all 164 gradual trials were missed. The abrupt trials left 431 large errors. Keep the conservative detector optional.

**E9. Cross-scroll check.** With E5 unchanged, run both small enclosed holes in the PHerc0211 suite. Scores were 94.30 and 95.72. Both underperformed the published RF and S5 scores. Hole 5 had worse median geometric error than E0.

**E10. Exploratory detector.** To catch distributed transitions, threshold maximum local metric stretch at 1.075, close small breaks and find enclosed cores. Both injected CT islands were repaired. Two untouched tiles were damaged and 56,477 large errors remained in the tapered trials. Reject for routine use. These reruns are development evidence only.

**E11. Reproducibility.** Add a flat-profile tie guard, reformat the code, test missing chunks and poison hidden inputs with NaNs. Eight unit tests passed. Repeated full runs reproduced the non-timing JSON data and meshes within the verifier tolerances. The tabulated peak was 111.84 MiB. Another run reached 119.41 MiB. The scorer is local to the nearest-node neighborhood. Global closest-point guarantees are outside this test.

## Releases 2 and 3 • December 20, 2026

| Hypothesis and change | Quantitative test | Decision |
|---|---|---|
| Re-register normals four times and constrain the grid | Public cases 1–3 rose from 41.04, 68.01, 65.08 to 72.44, 84.02, 67.33. Four smaller cases declined | Keep adaptive optional. Case 1 area is inflated |
| Require agreement between geometric and CT drift estimates | 4,304 to 40 large errors on injected gradual shifts. No edits in 21 actual drafts | Experimental only. Injections overstate benefit |
| Reveal seven correspondences where solvers disagree | Scores improved in all three large cases. One wrong winding reduced 6 of 42 scores below unguided | Require confirmation, permit skipping |
| Transfer fixed solvers to A–C | Single pass 82.84 vs thin plate 52.15. Adaptive 70.15 | Preserve single-pass default. Extra CT margin on B was fetched without changing a parameter |
| Supply the same points to simple geometry | Thin plate beat adaptive in two of three distance-guided small cases | Attribute gains to both information and method |
| Test 10, 15, 20, 24 and 30 voxel profiles with and without cycle weighting | With projection, 24 vs 15 raised A from 82.82 to 92.89 and lowered B from 73.78 to 72.30 | Record all 60 combinations. Five missing blocks added before completing sweep |
| Project once to retain single-pass accuracy while reducing roughness | D–I mean 64.94 vs 65.15. Mean 95th-percentile bend fell from 21.85° to 4.04° | Keep projection optional. Six regions with four correlated views each |
| Longer profiles on D–I | Wide 66.87 vs 46.35 for plate. Lost on three directions and an earlier PHerc0139 hole | Retain optional mode. No post-hoc routing rule |
| Reproducibility | Non-timing JSON and mesh checks passed across four groups. All five new comparison figures reproduced byte for byte | Release for independent review. Browser preview and real operator trial pending |

Machine-readable logs are in results, phase2, phase3 and directions. The protocol and complete V3 results are summarized in Findings.md.

## Release 4 • cross-scroll transfer

The registered PHerc1447 w062 mesh has a coarser native step than previous fixtures. The locked protocol supplies a subdivided boundary and measures agreement only at hidden native vertices. The primary wide variant averaged 63.00 vs 34.31 for thin plate. Four updates led with 65.65. K from the left failed severely, 36.47 vs 84.19. A missing block at 104/31/30 interrupted the first pass. After retrieving it, two complete executions agreed. No settings were changed. The five variants remain explicit. See CrossScroll.md.
