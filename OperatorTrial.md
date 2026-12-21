# Operator trial • proposed, no observations yet

The question is whether a tracer can complete a correct extension faster and with fewer interventions. A geometric proxy alone cannot establish this.

1. Recruit experienced tracers and a separate adjudicator. Select natural failures from at least two additional scrolls before running either method. Record the scroll, scan level, original tracer settings, initial area and mask. Preserve every attempt and define an acceptable result with the adjudicator before revealing methods.
2. Match regions by area and difficulty. Randomly assign current workflow or the proposed tool within matched pairs and balance the order across tracers. Avoid showing the same patch twice to a tracer. Start from identical trusted boundaries. Hide reference meshes and scores. Keep failed attempts in the denominator.
3. Time from opening the task to a saved mesh that passes review. Include corrections, external inspection, loading, abandoned segments and retries. Count manually placed points, curves and undo actions. The CSV review_ms field is approximate in-page time only. Use an independent clock.
4. Save same-scale surface renders, several evenly spaced XY slices, TIFXYZ meshes and source settings. Have the blinded adjudicator count distinct confirmed transitions between physical sheets, incomplete regions and self-intersections. Document ambiguous cases separately. Compare accepted area per operator hour and confirmed switches per square centimeter. Require acceptable winding identity before crediting speed.
5. Publish all paired results and uncertainty by scroll and operator. Do not treat vertices as independent replicates. Report training time, failed attempts and software defects. Obtain permission before sharing any volunteer feedback or nonpublic data.

Suggested CSV header

```csv
trial,scroll,region,operator_code,method,order,elapsed_s,manual_points,curves,undos,retries,accepted_mm2,confirmed_switches,ambiguous_regions,self_intersections,accepted,notes
```
