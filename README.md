KISS-ICP on Newer College 01_short_experiment & KITTI Sequence 04

Author: Tsion Kinde (UGR/2656/16) — Addis Ababa University

Curriculum Item: Combination 5 — KISS-ICP and FAST-LIVO2
Summary of Results
Dataset / Run	Configuration	Scans / Poses	ATE RMSE	RPE / KITTI Error	Runtime	Status
Newer College (01_short_experiment)	HTTP stream (ouster_scan-001.zip, ~1.04 Hz sparse)	270 matched poses	4.45 m	RPE (10 m) 1.88 m; KITTI trans 6.74%	—	Reported (non-reproducing sparse rate)
Newer College Appendix B	Voxel sweep (0.50 m via /tmp/kiss_voxel_0.5.yaml)	255 / 321 (~1,365 proj.)	~4.0–5.2 m (est.)	—	—	Provisional / unverified
KITTI Sequence 04 (Baseline)	KISS-ICP v1.3.0 (recorded.tum, default voxel)	271 scans	0.2432 m	RPE 0.0245 m; KITTI trans 0.3853%	83.0 ms/scan	Verified (recording.mp4)
KITTI Sequence 04 (Part 6 Ablation)	KISS-ICP v1.3.0 (recorded_voxel_2.0.tum, mapping.voxel_size=2.0)	271 scans	0.2798 m	RPE 0.0362 m; KITTI trans 0.4269%

Environment
OS / Middleware: Ubuntu 22.04.5 LTS on WSL2, ROS 2 Humble (32 MiB Fast DDS shared-memory profile)
KISS-ICP: Commit 1ffa7d7512f10bfc8b1185095011fa31184019e3 (2026-05-04); live KITTI demo reports KISS-ICP v1.3.0
Build Tooling: CMake 3.28.4 (installed in a dedicated Python virtual environment to satisfy Sophus)

Build
python3 -m venv ~/cmake_venv && ~/cmake_venv/bin/pip install "cmake==3.28.*"
mkdir -p ~/cmake-bin && ln -sf ~/cmake_venv/bin/cmake ~/cmake-bin/cmake
export PATH="$HOME/cmake-bin:$PATH"

mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
git clone https://github.com/PRBonn/kiss-icp
git -C kiss-icp checkout 1ffa7d7512f10bfc8b1185095011fa31184019e3
cd ~/ros2_ws && source /opt/ros/humble/setup.bash
colcon build --packages-select kiss_icp

Running the Workflows
Option A: HTTP-Streamed Newer College Run (~2 GB traffic, no 98.5 GB bag)

Export in both terminals before launching:

export FASTRTPS_DEFAULT_PROFILES_FILE=/path/to/repo/config/shm.xml
source ~/ros2_ws/install/setup.bash
Terminal 1:
ros2 launch kiss_icp odometry.launch.py topic:=/os1_cloud_node/points
Terminal 2 (the reported run used --max-scans 1200 and stopped at 270 poses):
python3 scripts/stream_kiss.py --max-scans 1200
Option B: Local Bag Replay (Newer College 2020 01_short_experiment)

Download the bags and ground_truth/registered_poses.csv from Hugging Face (ori-drs/newer_college_dataset) into ~/ncd, then:

python3 -m venv ~/venv && ~/venv/bin/pip install rosbags evo
./scripts/convert_bags.sh

Run in three terminals (each after source ~/ros2_ws/install/setup.bash):

# Terminal 1
ros2 launch kiss_icp odometry.launch.py topic:=/os1_cloud_node/points

# Terminal 2
cd ~/ncd && ros2 bag record -o run_default /kiss/odometry

# Terminal 3
cd ~/ncd && for b in bags/part*; do ros2 bag play $b; done

For voxel-size overrides, pass a parameter file (--params-file /tmp/kiss_voxel_0.5.yaml for ros2 run or config_file:=/path/to/voxel05.yaml where supported by your launch setup).

Option C: KITTI Sequence 04 Demo & Part 6 Ablation (recording.mp4)
scripts/run.sh 04 recorded
python3 scripts/evaluate.py 04 results/04/recorded.tum | tr -s ' ' '\n'

scripts/run.sh 04 recorded_voxel_2.0 mapping.voxel_size=2.0
python3 scripts/evaluate.py 04 results/04/recorded_voxel_2.0.tum | tr -s ' ' '\n'
Evaluation
python3 -m venv ~/venv && ~/venv/bin/pip install evo && source ~/venv/bin/activate
python3 scripts/evaluate_ncd.py registered_poses.csv kiss_odometry.tum
evo_ape tum gt.tum kiss_aligned.tum -a
evo_rpe tum gt.tum kiss_aligned.tum --delta 10 --delta_unit m --all_pairs

Or for local bag runs:

cd ~/ncd && source ~/venv/bin/activate
/path/to/this/repo/scripts/run_eval.sh run_default
