# A third scroll test on PHerc1447

**Question.** Can the PHerc0211 wide solver extend a trusted strip on another scroll, with no new tuning or supplied corrections?

**Result.** Across four spatial regions of the [public w062 segment](https://scrollprize.org/data_browser/PHerc1447), the wide solver scored **63.00/100** versus **34.31** for thin plate. It scored higher in 15 of 16 orientations. On K from the left it fell to **36.47** against **84.19**. The four-update alternative averaged 65.65, the highest here. Wide was the primary comparison fixed in [PLAN4.md](PLAN4.md). Each location was tested from four sides, so there are four spatial units. This tests agreement with a community reconstruction, whose sheet identity has not been independently established. No text recovery is claimed.

| Region and grid center | Thin plate | Single | Four updates | Projected | Wide |
|---|---:|---:|---:|---:|---:|
| J · 56, 137 | 27.13 | 69.82 | 68.25 | 69.10 | 67.73 |
| K · 18, 342 | 46.98 | 58.59 | 67.52 | 58.33 | 55.47 |
| L · 201, 131 | 39.70 | 60.64 | 71.99 | 60.00 | 63.68 |
| M · 159, 346 | 23.44 | 52.84 | 54.83 | 51.84 | 65.12 |
| **Mean** | **34.31** | **60.47** | **65.65** | **59.82** | **63.00** |
| Zero-credit observations of 1,872 | 1,050 | 406 | 306 | 425 | 337 |
| Mean distance in voxels | 13.45 | 4.18 | 3.53 | 4.20 | 3.85 |
| Median solver time in ms | 32.91 | 58.21 | 217.46 | 74.51 | 82.07 |

A nominal spacing of 12 voxels sets the zero-credit cutoff at six voxels. A lateral miss beyond three voxels also earns zero. The primary contrast persisted at assumed spacings of 10 and 16 voxels, with scores of 57.63 vs 31.76 and 70.71 vs 38.88. Only 19.34% of wide estimates were within one normal voxel. Flags are scoring failures, not physical switch counts. The process peaked at 124.33 MiB on an M3. Timing covers the solver including cached local CT reads, excluding download, reference scoring and exports.

## How to read the comparisons

Each row shows a CT texture and a median-Z XY section for each method. Orange marks the prediction and cyan the public reference. All starting edges are shown. Inspect the full meshes before drawing conclusions about continuity.

- [Top edge](cross_scroll_edge_0.png)
- [Right edge](cross_scroll_edge_1.png)
- [Bottom edge](cross_scroll_edge_2.png)
- [Left edge, including the loss on K](cross_scroll_edge_3.png)
- [All 80 trial measurements](cross_scroll_native.csv)

## What was hidden

The public grid has about 20 voxels per step. Four 13 × 13 native patches were selected for valid coverage and low storage cost, one in each quadrant. Four native rows supply the trusted strip. Fourfold linear subdivision within those rows gives 13 × 49 dense trusted vertices. The solver extends another 36 × 49 dense vertices. Only the **117 original withheld vertices** per direction contribute to the score. The test does not credit points interpolated between them. Dense reference interpolation supplies normals, area and visualization. No target coordinates are passed into inference.

The protocol and solver were frozen before sampling the CT. One additional edge block was needed by four-pass alignment on M. All methods were rerun with this block, without changing the sites or settings. A second complete execution reproduced scores, valid masks and coordinates within the specified 0.001 voxel tolerance. These are same-machine checks. No independent reviewer or natural switch count is available.

See [DATA.md](DATA.md) for credits, [Findings.md](Findings.md) for the earlier scrolls and [OperatorTrial.md](OperatorTrial.md) for the proposed human comparison. Full trial metadata, flags, area, roughness, spacing sensitivity and timings are in cross_scroll/transfer.json.
