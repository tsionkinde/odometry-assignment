#!/usr/bin/env bash
# Usage (from ~/ncd, with ~/venv active): run_eval.sh run_default
set -e
run=$1; S=$(cd "$(dirname "$0")" && pwd)
mkdir -p "out_$run"; cp registered_poses.csv "out_$run/"
cd "out_$run"
evo_traj bag2 "../$run" /kiss/odometry --save_as_tum
python3 "$S/evaluate_ncd.py" registered_poses.csv kiss_odometry.tum | tee result.txt
evo_ape tum gt.tum kiss_aligned.tum -a --save_plot ape.pdf | tee ape.txt
evo_rpe tum gt.tum kiss_aligned.tum --delta 100 --delta_unit m --all_pairs | tee rpe.txt
evo_traj tum kiss_aligned.tum --ref gt.tum -a --plot_mode xy --save_plot traj.pdf
