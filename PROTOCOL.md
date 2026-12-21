# Test plan locked before running the held-out predictions

Development uses PHerc0139 w059 L2 (40 by 40 hole). Variants tried on development are retained as ablations. Select smooth because it minimized wrong cells and had the lower mean distance of the two zero-error-count variants. Primary follow-up is w056 L1 (40 by 40 extension), with its original published K and S. Score only smooth, thin plate, and brightest sample there. Primary criterion is fraction of wrong or uncovered cells. Also show the continuous score, distance and bending. Baselines from published JSON are known. Target coordinates and normals are excluded from the solver. This is a spatial holdout, not a blind competition test.

Additional w056 tests use two nonoverlapping 17 by 17 crops centered at UV (112,75) and (110,115), row first, based on maximum distance to chunk bounds. Test removal of an abrupt 9 by 9 island displaced by plus/minus one nominal winding along the reference normals. The solver receives neither target mask nor reference normals. Check an unmodified copy as well.

PHerc0211 stress test uses every fully valid 48 by 48 tile on a non-overlapping origin-aligned lattice. Inject a radius 9 disk at the center. Test both signs of 12 voxels, abruptly and with a 5-cell linear taper. Include every failure. Controls are untouched tiles. Use the same detector with geometry-only thin plate recovery, since no PHerc0211 CT is needed for this test. Tapered transitions probe a known limitation. These are controlled faults, not naturally observed switches. No test case is used to change the selected method.

## Additional cross-scroll evaluation

After the primary results, run the same frozen reconstruction and two baselines on both published enclosed PHerc0211 hole cases (#4 and #5), without selecting by outcome. These two share one sheet and nearby context. They are not two independent scrolls. The three larger non-hole cases are outside this additional hole test. The same sheet is used for detector stress testing, which does not fit or change the reconstruction.
