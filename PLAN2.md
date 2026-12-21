# Follow-up test plan

The previous four cases are now development data. Apply the existing smooth solver and baselines to all remaining three PHerc0211 cases with only the missing-normal boundary fix. These are new reconstruction evaluations. The original stress test used reference tiles across this sheet. Published results are visible, so these are not blind data. Cases 1 and 2 share a target. Use cases 1 and 2 for any subsequent solver development and keep case 3 separate from tuning. All original targets stay in the results.

For drift detection, use separate areas for tuning and testing. Always include a clean control with each injected error and score false changes explicitly. Evaluate the detector separately on unmodified outputs of a real reconstruction method. No injected trial counts as a measured natural switch. Test regions sharing CT or anchors are correlated.

## Frozen solver selection

Use four updates, anchoring weight 0.05 and three local/global metric projections per pass. On cases 1 and 2 this gave a higher paired mean score than the smaller tether weights and delayed tightening. The first target still has inflated area. Test on case 3 once, and run the unchanged method on all four previous examples for regression analysis. Compare the preexisting single pass, multi-pass and published results side by side. If a required CT margin is absent, add the missing chunk without changing parameters.

## Drift trial freeze

Use windows.json, fixed before detector evaluation on PHerc0211. On each reference, take 12×12 cores on a stride of 12 starting at (4,4), with a four-cell collar. Require full valid context and a CT chunk at each of the eight ±20 voxel corners of every core vertex. These crops are correlated within each sheet. Missing chunks may be fetched without changing the window list. PHerc0139 is development. PHerc0211 is transfer to another scroll for this detector. The earlier geometry study and solver used overlapping reference data, so this is not an external test.

Use 12 voxels as nominal spacing. Test the unmodified reference, one signed elliptical gradual shift, one signed left-to-right transition corrupting the collar and actual thin-plate and local intensity drafts. Each injected offset peaks between 10 and 14 voxels. Count same-index absolute normal error ≥6 voxels inside the core. Apply the correction only when a region of at least five same-sign cells exceeds both thresholds and opposite-band drift is ≤0.80 winding. Otherwise, strong opposite-band drift returns a warning and no edits. Report clean warnings and edits separately. No patch counts as a separate scroll.

## Exploratory sparse guidance test

Use all three large cases and the same four-pass solver. Request 1, 3 or 7 perfect point correspondences per case, using either sequential farthest placement or that distance multiplied by one plus smoothed single versus four-pass disagreement divided by six and capped at three extra units. Select locations without target coordinates. Reveal exactly the requested coordinates, exclude them from scoring in both arms, retain every result. This experiment follows examination of the zero-pin results. It models an idealized oracle, not measured human effort.

## Wrong winding stress test

Freeze the seven disagreement requests. Replace one of the seven measured points by a point exactly one local spacing along the reference normal in each direction. Test each rank individually, all 42 combinations. Compare the other vertices against the same zero-point control. Count lost scores and proxy regressions separately. This stress test deliberately approximates an annotator selecting an adjacent sheet. It cannot estimate the probability of that mistake.

## Spatial holdout on PHerc0211

Freeze the methods above. Use three 32 × 32 crops centered at grid (423,28), (544,32), (688,395), with 16 rows and columns before the center, excluding every complete v1 stress tile, drift window and upstream case rectangle. Choose by minimum number of 128³ blocks with 25 voxels of margin among every third valid center in row-major order, then by row and column, retaining a 56-cell minimum Chebyshev separation. These are compact patches from one annotated sheet. They are biased toward low data cost. Do not infer external performance.

Give the first eight rows, hide the final 24 and measure plate, single pass, adaptive and the two seven-point policies. Use reference normals from finite differences and nominal 12-voxel spacing. Exclude requested vertices from both paired scores. Keep all crops. No retuning or substitution after observing results. This is a separate local protocol from the published benchmark.
