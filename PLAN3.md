# Follow-up after unblinding A–C

The five prespecified arms in phase3/holdout.json are closed. The first A run stopped after the B baseline because the extrapolated profile required one extra block (34/38/32). It was retrieved and all arms run unchanged. Further comparisons on these regions are exploratory.

1. Give thin plate, single and adaptive the same seven coordinates and exclude those from every score. Include both placement rules. Use A–C and large cases 1–3.
2. Test a simple smoothing alternative. Use one Hessian fit of weight 1 after single pass and optionally three metric projections with tether 0.05, without realigning. Measure area, bend and failures against both earlier versions. Keep old defaults.
3. Build a local CT inspector for seven points. Evaluate the attainable geometry if an oracle places a point on the draft normal, rounded to a voxel and clipped to ±15 voxels. This projects the same-index reference onto the line. It does not measure actual human use. Compare all three solvers, report all cases including out-of-range measurements.

## Additional locked spatial comparison

The width experiment requires five more Zarr blocks. Re-run the full sweep after adding them. No change to the benchmark protocol based on that rerun. For a new directional check, exclude the full A–C windows in addition to all earlier case rectangles, complete v1 stress tiles and drift windows. Take the first six 36 × 36 centers from select_rotation.py. Selection uses grid validity, proximity and storage footprint with 27 voxels of padding, never the solver errors. Centers are (27,101), (257,28), (317,24), (507,29), (643,581) and (293,402). Give the first nine rows after 0, 1, 2 or 3 quarter-turns. Hide the other 972 vertices. The four views share a region. Aggregate within region first and report all six, including the worst direction.

Compare thin plate, original single pass, adaptive, a single pass followed by Hessian smoothing and metric projection, and a wider version of the latter with 24-voxel half-width. No simulated pins. Primary contrast is standard-width projected single pass versus thin plate. Also compare against unprojected single pass on accuracy and bend. Report estimated failures with a nominal half-spacing of six voxels and three-voxel lateral tolerance. Retain all results and fetch actual missing blocks as required. Use no new tuning here.
