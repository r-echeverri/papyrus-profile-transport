#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
dest=${1:-rerun}
if test -e "$dest"; then echo "Choose a new output folder"; exit 1; fi
"${PYTHON:-python}" fetch.py data --offline
"${PYTHON:-python}" -m unittest -v
"${PYTHON:-python}" bench.py data "$dest/original"
"${PYTHON:-python}" experimental.py data "$dest/original"
"${PYTHON:-python}" verify.py "$dest/original"
"${PYTHON:-python}" followup.py data "$dest/v2"
"${PYTHON:-python}" evaluate2.py data "$dest/v2"
"${PYTHON:-python}" evaluate2.py data "$dest/v2" --ablate
"${PYTHON:-python}" anchors.py data "$dest/v2"
"${PYTHON:-python}" sensitivity.py data "$dest/v2"
"${PYTHON:-python}" mispin.py data "$dest/v2"
"${PYTHON:-python}" drift_trials.py data "$dest/v2" --dev
"${PYTHON:-python}" drift_trials.py data "$dest/v2"
"${PYTHON:-python}" draft_check.py data "$dest/v2"
"${PYTHON:-python}" verify.py "$dest/v2" phase2
"${PYTHON:-python}" gallery.py data "$dest/v2"
"${PYTHON:-python}" holdout.py data "$dest/v3"
"${PYTHON:-python}" controls.py data "$dest/v3"
"${PYTHON:-python}" regress.py data "$dest/v3"
"${PYTHON:-python}" width_test.py data "$dest/v3"
"${PYTHON:-python}" verify.py "$dest/v3" phase3
"${PYTHON:-python}" rotation.py data "$dest/directions"
"${PYTHON:-python}" verify.py "$dest/directions" directions
"${PYTHON:-python}" comparisons.py data "$dest"
"${PYTHON:-python}" transfer.py data "$dest/cross_scroll"
"${PYTHON:-python}" verify.py "$dest/cross_scroll" cross_scroll
"${PYTHON:-python}" transfer_report.py data "$dest"
