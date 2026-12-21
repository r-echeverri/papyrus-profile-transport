# Can CT profiles repair a papyrus mesh on an M3?

**Research note • 20 December 2026 • Local surface reconstruction**

**Finding.** Given trusted anchors and a target mask, local profile registration recovered a difficult 1.9 mm extension on PHerc0139. The benchmark score rose from 48.15 to 97.79. Two additional PHerc0211 holes showed smaller gains over the same geometric baseline. Both had better published alternatives. Finding where to repair a draft remains the larger unsolved problem.

## What to tackle first

1. **Recover a marked region without changing its trusted boundary.** Measure how the local CT signal shifts between adjacent normals. Solve once for coherent offsets tied to known cells. This supports missing regions and replacement of an identified faulty patch.
2. **Identify gradual switches before trusting new growth.** Long-edge tests fail when a layer transition spans several cells. Surface strain, signal ambiguity and independent anchors could inform when to stop. Test on actual failed growth trajectories.
3. **Prevent error propagation during Copy Out/In.** Transfer a proposed patch to a neighboring wrap, then trace back. Reject inconsistent returns or changes in local layer order. Round trips alone can still agree on a wrong layer.

These priorities follow [the official open problems](https://scrollprize.org/2026_open_problems) and a review of recent work. The scores below are judgments from 1 to 5, where 5 is favorable. They describe expected value before testing.

| Rank | Approach | Novelty potential | CPU efficiency | M3 feasibility | Impact |
|---|---|---:|---:|---:|---:|
| 1 | Anchored graph of CT profile shifts | 3 | 5 | 5 | 5 |
| 2 | Detect gradual switching and abstain | 4 | 4 | 4 | 5 |
| 3 | Check layer order during reciprocal transfer | 4 | 3 | 4 | 5 |
| 4 | Trace fibers across ambiguous contacts | 3 | 3 | 3 | 5 |
| 5 | Refine sampling where curvature is high | 2 | 4 | 4 | 3 |
| 6 | Smooth normals and curvature alone | 1 | 5 | 5 | 2 |

## Prior work and scope

- [GrowPatch source](https://github.com/ScrollPrize/villa/blob/main/volume-cartographer/core/src/GrowPatch.cpp) already balances snapping, normal direction, straightness, spacing and corrections. Merged predictions can lead a local tracer to a different winding. Copy Out/In can inherit a bad source patch.
- [Lasagna](https://github.com/ScrollPrize/villa/tree/main/lasagna) supports non-intersecting stacked grids and correction points. The official overview describes heavier optimization and the need for normal and density predictions. Multi-sheet fitting is established.
- [ScrollFiesta](https://github.com/Hob3rMallow/scrollfiesta_public) uses direction and order to separate contacts and reconciles tiles. Reproduction of its documented pipeline requires the companion predictor and assembly stages. A local patch repair could complement it.
- [HerculeX](https://github.com/adambetka2/HerculeX) already combines CPU tracing, a graph of normal-profile peaks and integer winding optimization. Its PHerc1545 packing reports 16.9% repeated coverage from folds or residual errors. That percentage is not a switch rate.
- [Spiral fitting](https://arxiv.org/abs/2512.04927) supplies global organization. Sparse constraints can leave the local sheet ambiguous. Our method assumes a usable local parameterization and cannot assign a global winding.
- [SurfNet and the recto local solver](https://github.com/nestorvfx/RectoLocalScrollSolvers/tree/54435f432b755469c4214105037507f667dd18f9) are the closest comparisons. Their [supplement](https://github.com/nestorvfx/RectoLocalScrollSolvers/blob/54435f432b755469c4214105037507f667dd18f9/docs/SUPPLEMENTARY.md) documents 80 PHerc0139 cases. The recto solver already integrates layer slopes with Poisson solves. SurfNet estimates offset distributions. The November [prize record](https://scrollprize.org/winners) also recognizes ATLAS-15k, ScrollFiesta and HerculeX.

**Candidate contribution.** The distinct implementation combines symmetric pairwise subvoxel registration, hard boundary values and a sparse curvature penalty on offset in one CPU solve. Neither profile matching nor gradient integration is new. Priority for this combination is unverified. Only the local baselines below ran on this Mac.

## Algorithm

1. Discard the target coordinates. Use nestorvfx's thin-plate fill to initialize a regular quad grid from trusted vertices. Estimate normals from that grid, including one-sided differences at edges.
2. Read CT along each unit normal at integral offsets −15 through +15 voxels. Use trilinear sampling and Gaussian smoothing with σ = 0.8 voxel. Include one ring of fixed neighbors.
3. For each four-connected edge, average normalized cross-correlation in both directions over lags −4 through +4. Fit a parabola near the maximum for the offset difference δ. Use the squared peak correlation with a 0.05 floor before squaring as edge weight. Flat profiles contribute zero shift.
4. With B the edge incidence matrix restricted to free columns and d the offsets, minimize

   **Σₑ wₑ ((Bd)ₑ − δₑ)² + 0.12 ‖BᵀBd‖².**

   Fix known offsets at zero. Solve the sparse system and displace each target vertex along its initial normal. The lag bound is local. Integrated offsets can exceed it. Neither a winding label nor a no-crossing theorem follows from this formulation.
5. Preserve grid connectivity. Export float32 TIFXYZ and recompute bounds. A fixed grid can still self-intersect. Coarse sampling, severe turns, tears, incorrect anchors and repeated profiles can invalidate the model.

## Real CT tests

The developer chose variants on w059. The implementation was frozen before scoring w056. Two additional PHerc0211 holes were then evaluated with the same parameters. All four supplied masks hide the target coordinates. The two PHerc0211 cases share a sheet and adjacent context. They are not independent replicates. Published baseline results were visible before evaluation. No external team has replicated the results.

| Target | Cells | Thin plate | Brightest sample | Proposed | GrowPatch¹ | GrowPatch + SurfNet¹ | SurfNet¹ | Recto¹ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PHerc0139 w059, development | 1,600 | 74.24 | 75.62 | 91.82 | 68.21 | 88.41 | 92.20 | 91.05 |
| PHerc0139 w056, held out | 1,600 | 48.15 | 50.96 | **97.79** | 79.58 | 83.42 | 90.79 | 52.23 |
| PHerc0211 hole 4 | 2,304 | 87.23 | 91.54 | 94.30 | 10.34 | 36.58 | 97.76 | 97.83 |
| PHerc0211 hole 5 | 1,444 | 95.14 | 90.56 | 95.72 | 13.57 | 39.80 | 97.76 | 99.63 |

¹ Published scores from the pinned benchmark, tags G, GF4CmedK, S5 and RF. These were not rerun here. The local triangle scorer reproduced the published thin-plate scores on all four cases to four decimals on a 0–1 scale. Other pipelines have different inputs, hardware and timing boundaries.

**How to read the score.** Following the benchmark, find the closest point on triangles of the 4×4 quads surrounding the nearest candidate node. Project its error onto the reference normal. Lateral distance above 3 voxels counts as uncovered. Full credit extends to 2 voxels, declining linearly to zero at half the local winding spacing. Uncovered cells also score zero. The wrong-sheet proxy flags either condition. Closely packed layers can fool this measure. Connected flagged regions are four-connected groups on the target grid. They do not count confirmed physical jumps.

| Case | Flagged cells before → after | Flagged regions | Median absolute normal error, voxels | 95th percentile bend | Area, mm² before → after (reference) | Median ms before → after |
|---|---:|---:|---:|---:|---:|---:|
| w059 | 220 → 0 | 1 → 0 | 1.625 → 1.247 | 5.1° → 19.0° | 3.292 → 3.391 (3.343) | 41.4 → 66.9 |
| w056 | 606 → 0 | 1 → 0 | 4.633 → 1.061 | 0.4° → 11.5° | 3.438 → 3.476 (3.445) | 31.9 → 56.3 |
| Hole 4 | 32 → 0 | 2 → 0 | 1.188 → 0.982 | 2.0° → 17.6° | 5.103 → 5.162 (5.130) | 57.9 → 90.6 |
| Hole 5 | 0 → 0 | 0 → 0 | 0.849 → 1.080 | 2.2° → 19.6° | 3.162 → 3.211 (3.181) | 35.2 → 58.0 |

Reconstruction increased local roughness in every case. Bend measures neighboring first-triangle normals in the interior. Area sums both triangles in fully targeted quads at 9.362 µm per voxel. A larger area can reflect noise. Hole 5 had worse median error and mean surface distance even though its continuous score rose. Coverage after repair was 100% under the benchmark rule. The measurements cover only about 15 mm² in total.

**Compute.** Eight-core M3, 24 GB unified memory, 918 GiB free at start. Five calls per variant including thin-plate fitting and local CT access, excluding network, scoring, TIFXYZ I/O and rendering. Whole benchmark peak RSS was 111.84 MiB in the tabulated run, including scoring. Timing varied between runs. Metal was not benchmarked. Sparse systems at this size ran in under a tenth of a second on CPU in the tabulated medians.

**Annotation.** Known masks supplied 4,800, 1,600, 4,556 and 3,631 anchors respectively. No additional clicks were supplied during reconstruction. There was no timed operator study. Manual corrections saved and the physical switch count remain unknown.

## Automatic detection remains experimental

The first detector cuts grid edges longer than 1.65 times the median for that axis. It proposes small enclosed components only. The candidate occupies at most one quarter of the valid grid. Two injected 9×9 islands in 17×17 crops exceeded that cap. Both were missed. In a second test, 82 disjoint 48×48 tiles came from the PHerc0211 reference sheet. Each received both signs of a 12-voxel abrupt or tapered shift. No PHerc0211 CT was used for this geometry-only stress test.

| Test | First detector | Experimental strain detector |
|---|---:|---:|
| Untouched tiles edited | 0/82 | 2/82 |
| Abrupt trials triggering edits | 164/164 | 164/164 |
| Abrupt cells still ≥6 voxels off, of 41,984 initially | 431 | 278 |
| Gradual trials triggering edits | 0/164 | 159/164 |
| Gradual cells still ≥6 voxels off, of 66,912 initially | 66,912 | 56,477 |

The stress test measures same-index normal error, distinct from triangle scoring. The exploratory detector was designed after seeing the original failures. It fixed both small CT injections in a rerun but introduced 60 large errors on clean controls. It is excluded from the CLI. The next decisive experiment is a locked evaluation on naturally failed tracing outputs with verified sheet identity, larger cross-scroll regions and blinded human correction counts.

## Prize assessment

The [Progress Prize rules](https://scrollprize.org/prizes) list December 31, 2026 at 11:59 p.m. Pacific for the current round. They favor early release, community use, reproducibility and diverse side-by-side results. For unwrapping, substantial surface renders showing fibers and matching XY sections are important. Permissive open source is required to accept an award. This prototype provides small examples and compatible files. It still lacks broad, independently reviewed evidence and direct VC3D integration. No prize claim or public release has been made.

See DATA.md for scan attribution and terms. The figure in results/comparison.png includes every real CT case, the median target Z slice and the baseline and repaired surface samples. White gaps denote missing context outside the solver's sampled region. The PHerc0211 sheet is nearly tangent to the XY plane, so small shifts can change the intersection substantially.
