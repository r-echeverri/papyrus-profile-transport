# Can CT profiles extend a mesh from one trusted edge?

**Papyrus Profile Transport · Research release 3 · 20 December 2026**

The strongest evidence is for filling a marked extension. On six spatially reserved regions of PHerc0211, a single pass of CT registration followed by metric projection scored **64.94/100** versus **46.35** for thin-plate geometry. This was the primary comparison fixed before accessing those CT blocks. The secondary wider variant reached **66.87**, with failures in three of 24 directions. This is a local reconstruction experiment. An independent operator has yet to verify winding identity or time saved.

## Experimental design

The public RectoLocalScrollSolvers cases were used for development. Three new 32 × 32 crops called A–C were reserved before the first test. After studying those results, six further 36 × 36 crops called D–I were reserved for a second test. The crops exclude the published case rectangles, earlier complete stress tiles and detector windows. The directional study also excludes A–C. The selection script orders valid candidates by the number of CT blocks needed, with deterministic tie breaking and separation. This favors compact regions. Geometry was available for selection and scoring, and every target XYZ value was replaced by −1 before inference. A crop's reference normals only enter the scorer.

All nine crops come from one reference sheet. CT neighborhoods can overlap and reference meshes can contain errors. The four directions are repeated observations of one location. There are six spatial units in the directional study. No external team has reproduced these findings. The project includes an earlier second scroll, PHerc0139, only in development and regression checks.

### A–C · One supplied edge

Each trial has 256 trusted vertices and 768 hidden vertices. The frozen methods use zero extra points unless indicated. Exact seven-point results use 761 scored vertices and simulate registered coordinates. They are a separate task.

| Patch | Thin plate | Single | Four updates | Seven by distance | Seven by disagreement |
|---|---:|---:|---:|---:|---:|
| A | 49.14 | 82.46 | 55.09 | 93.25 | 92.37 |
| B | 40.65 | 73.70 | 65.42 | 87.21 | 84.30 |
| C | 66.67 | 92.36 | 89.93 | 95.64 | 95.04 |

Without added points the single pass averaged 82.84 against 52.15 for thin plate. Flags fell from 804 to 108 across 2,304 vertices. The four-pass solver was worse than single pass in every row. The seven-point distance method reduced the adaptive solver's flags from 216 to 16 on the same 2,283 unmarked vertices. Its stronger rival was simple interpolation supplied with the same information. With identical distance points, thin plate scored 95.36, 89.14 and 95.48. Thus the CT method lost two of these three comparisons. The voluntary reviewer is experimental.

### D–I · Four possible starting edges

Each direction has 324 trusted and 972 target vertices. For each region we average the top, right, bottom and left starting edges, then average the six region means. Both projected variants regularize the local grid after estimating offsets. The wide variant samples 49 values instead of 31 per normal.

| Region | Thin plate | Single | Four updates | Projected | Wide |
|---|---:|---:|---:|---:|---:|
| D | 35.38 | 64.45 | 74.71 | 63.92 | 71.10 |
| E | 61.68 | 60.68 | 52.48 | 59.73 | 61.41 |
| F | 44.12 | 79.48 | 64.71 | 79.46 | 83.76 |
| G | 26.30 | 35.49 | 47.04 | 35.06 | 41.09 |
| H | 57.20 | 67.58 | 48.53 | 67.61 | 58.23 |
| I | 53.43 | 83.22 | 76.59 | 83.84 | 85.64 |
| **Mean** | **46.35** | **65.15** | **60.68** | **64.94** | **66.87** |

| Measure | Thin plate | Single | Four updates | Projected | Wide |
|---|---:|---:|---:|---:|---:|
| Flagged observations of 23,328 | 9,534 | 4,422 | 5,501 | 4,540 | 3,803 |
| Mean distance in voxels | 7.36 | 3.87 | 4.01 | 3.85 | 3.50 |
| Mean of 95th-percentile bends | 1.71° | 21.85° | 5.04° | 4.04° | 3.67° |
| Sum of areas averaged over directions, mm² | 12.014 | 12.376 | 12.235 | 12.185 | 12.203 |
| Median solver time in ms | 16.7 | 32.6 | 121.4 | 41.3 | 42.8 |
| Directions scoring higher than thin plate | — | 19 | 18 | 19 | 21 |

The reference area under the same averaging is 12.194 mm². Area uses triangles from complete target quads. Overlapping directions cannot be added to claim new papyrus area. Times are medians of three runs per case, summarized across 24 trials on the M3. They include CT access with local disk caching and exclude downloads, evaluation and export. The directional Python process peaked at 104.02 MiB including evaluation. Peak memory for A–C was 94.16 MiB.

The projected method improved the bend statistic over the unprojected single pass in 24/24 trials but outscored it in only 7/24. Smoothness can hide a wrong surface. Wide lost against thin plate on E from below (60.69 vs 82.37), H from above (62.31 vs 81.36) and H from below (66.33 vs 70.63). Its lowest score was 31.14 on G from the right. Region E was worse on average. Each orientation has a full figure in the directions folder. Inspect all of them. The center slice alone cannot verify a complete winding.

## Method and failure modes

A thin-plate estimate supplies the initial grid. The solver compares normalized CT profiles over lags from −4 to +4 voxels, averages the two matching directions and interpolates the peak. It integrates relative shifts on a four-neighbor graph. The edge weight is the squared peak correlation with a floor before squaring. A 0.12 penalty on the squared graph Laplacian discourages irregular shifts. Anchors remain fixed. Projection applies a second-difference and mixed-difference fit, then three local/global steps. A polar decomposition estimates orthogonal tangent frames and a sparse solve matches edge vectors to median trusted grid lengths with a 0.05 position penalty. The adaptive variant reorients normals and registers again four times with damping. No method guarantees topology, global winding assignment or absence of self-intersection.

Scoring follows the upstream credit rule using a local triangle search near the nearest mesh vertex. Full credit extends to two voxels of absolute normal error and falls linearly to zero at six voxels for the new crops. Lateral distance above three voxels also scores zero. Flags count these zero-credit vertices, including lost coverage. **A flag is not a confirmed physical sheet switch.** The reference spacing of 12 voxels is a protocol assumption. Published examples use their individual spacings. Bend compares neighboring facet normals. Nearest-surface agreement can mask tangential deformation.

### Earlier public cases and other methods

| PHerc0211 case | Thin plate | GrowPatch | SurfNet S5 | Recto RF | Single | Adaptive |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 17.01 | 0.78 | 29.80 | 48.65 | 41.04 | 72.44 |
| 2 | 25.58 | 9.67 | 50.85 | 79.11 | 68.01 | 84.02 |
| 3 | 41.50 | 67.84 | 64.56 | 69.96 | 65.08 | 67.33 |

GrowPatch, S5 and RF are upstream reported values from the pinned benchmark. Thin plate and our variants ran locally. The first two cases share a target and were used for tuning. On the third, adaptive trails GrowPatch, RF and the published GF4CmedK score of 73.44. We did not run those tools on D–I. There is no evidence of general superiority over current tracing tools. Regression testing on PHerc0139 showed wide at 98.59 on the extension but 80.64 on the hole, down from single pass at 91.82. Standard projection achieved 98.14 and 93.58 respectively.

### Correction and human effort

The drift gate repaired injected gradual errors on clean collars but made zero automatic edits across 21 unmodified solver drafts with 12,522 flagged observations inside inspected cores. It could not fix boundary-crossing shifts. Automatic identification remains unresolved. In earlier seven-point simulations, one wrong winding reduced scores below the unguided baseline in 6 of 42 runs. On large case 1, replacing exact disagreement-selected XYZ points with their projected, rounded normal offsets lowered the score from 83.56 to 59.76. The latter also trails an unguided score of 72.47 on the same vertices. The interface cannot fix a tangential mismatch through normal displacement alone. No reduction in actual manual effort has been established.

## Reproducibility and next decision

The development repository contains PLAN2.md and PLAN3.md, the earlier REPORT.md and EXPERIMENTS.md, deterministic results, meshes, raw performance logs in JSON, the exact data manifest and installation steps. See README.md for commands. Run a blinded comparison with experienced tracers on natural failures from new scrolls before claiming time saved or automatic switch prevention. The additional priority is substantially larger contiguous surfaces with visible fibers and matched independent tracer renders.

**Attribution.** Vesuvius Challenge CT Scans of Herculaneum Papyri, Angelotti et al. • https://scrollprize.org/data • Derived meshes and images under CC BY-NC 4.0. Cases, MIT baseline and scoring reference by nestorvfx at https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9. Full credits in DATA.md. Prize criteria at https://scrollprize.org/prizes.
