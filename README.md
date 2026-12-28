# KISS-ICP on Newer College 01 Short Experiment & KITTI Sequence 04

**Author:** Tsion Kinde (UGR/2656/16)  
**Institution:** Addis Ababa University  
**Curriculum Item:** Combination 5 — KISS-ICP and FAST-LIVO2 Evaluation

This project evaluates **KISS-ICP** on two LiDAR odometry benchmarks: the Newer College Dataset (`01_short_experiment`) and KITTI Odometry Sequence 04.

The evaluation includes:
- KISS-ICP on the Newer College dataset using HTTP-streamed Ouster LiDAR scans.
- An experimental voxel-size sweep documented in Appendix B.
- A baseline evaluation on KITTI Sequence 04.
- A voxel-size ablation experiment on KITTI Sequence 04 (`mapping.voxel_size=2.0`).

The objective is to evaluate odometry accuracy, relative pose error, translational error, and runtime under different configurations.

---

## 1. Summary of Results

### 1.1 Newer College Dataset

| Dataset / Configuration | Scans / Poses | ATE RMSE | RPE (10 m) | KITTI Translational Error | Status |
|---|---:|---:|---:|---:|---|
| `01_short_experiment` — HTTP stream | 270 matched poses | 4.45 m | 1.88 m | 6.74% | Reported; sparse-rate run |
| Appendix B — Voxel sweep (0.50 m) | 255 / 321 (~1,365 projections) | ~4.0–5.2 m (estimated) | — | — | Provisional / unverified |

**Important:** The HTTP-streamed Newer College experiment used sparse Ouster scans at approximately 1.04 Hz. The full 98.5 GB ROS bag could not be accommodated on the available laptop, so scans were streamed instead. Consequently, this experiment should not be interpreted as a full-rate reproduction of the original dataset.

The Appendix B voxel-size sweep is experimental. Its reported ATE range is an estimate and has not been independently verified.

### 1.2 KITTI Odometry — Sequence 04

| Configuration | Scans | ATE RMSE | RPE | KITTI Translational Error | Runtime |
|---|---:|---:|---:|---:|---:|
| Baseline (default voxel size) | 271 | 0.2432 m | 0.0245 m | 0.3853% | 83.0 ms/scan |
| Ablation (`voxel_size=2.0`) | 271 | 0.2798 m | 0.0362 m | 0.4269% | — |

**Baseline:** Verified using the accompanying `recording.mp4`.

**Ablation:** Results obtained using the modified voxel-size configuration.

The KITTI experiment provides a controlled comparison between the default KISS-ICP configuration and a larger voxel size.

---

## 2. Environment and Dependencies

### 2.1 System Environment

| Component | Version / Configuration |
|---|---|
| Operating System | Ubuntu 22.04.5 LTS (WSL2) |
| Middleware | ROS 2 Humble |
| DDS | Fast DDS |
| Fast DDS Shared Memory Profile | 32 MiB |
| KISS-ICP | Commit `1ffa7d7512f10bfc8b1185095011fa31184019e3` |
| KITTI Demo | KISS-ICP v1.3.0 |
| CMake | 3.28.4 |
| Build System | CMake / Colcon |

**Note:** CMake 3.28.4 was installed in a dedicated Python virtual environment to satisfy the Sophus dependency requirements.

### 2.2 Install CMake

Create a dedicated virtual environment and install the required CMake version:

```bash
python3 -m venv ~/cmake_venv

~/cmake_venv/bin/pip install "cmake==3.28.*"

mkdir -p ~/cmake-bin

ln -sf ~/cmake_venv/bin/cmake ~/cmake-bin/cmake

export PATH="$HOME/cmake-bin:$PATH"
```

### 2.3 Clone and Build KISS-ICP

Create a ROS 2 workspace:

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
```

Clone the official repository:

```bash
git clone https://github.com/PRBonn/kiss-icp
```

Checkout the evaluated commit:

```bash
git -C kiss-icp checkout 1ffa7d7512f10bfc8b1185095011fa31184019e3
```

Build the package:

```bash
cd ~/ros2_ws

source /opt/ros/humble/setup.bash

colcon build --packages-select kiss_icp
```

After building, source the workspace:

```bash
source ~/ros2_ws/install/setup.bash
```

---

## 3. Running the Experiments

Three workflows were used during the evaluation.

### Option A: HTTP-Streamed Newer College Experiment

This approach was used because the complete 98.5 GB ROS bag could not fit on the available laptop.

Instead, Ouster LiDAR scans were streamed over HTTP from the compressed dataset.

**Data transfer:** Approximately 2 GB.

**Reported configuration:**
- Dataset: Newer College `01_short_experiment`
- Input: `ouster_scan-001.zip`
- Approximate scan rate: 1.04 Hz
- Maximum requested scans: 1,200
- Matched poses: 270

#### Step 1: Configure Fast DDS

In both terminals, export the shared-memory configuration:

```bash
export FASTRTPS_DEFAULT_PROFILES_FILE=/path/to/repo/config/shm.xml

source ~/ros2_ws/install/setup.bash
```

Replace `/path/to/repo` with the actual repository path.

#### Step 2: Launch KISS-ICP

Open Terminal 1:

```bash
ros2 launch kiss_icp odometry.launch.py \
    topic:=/os1_cloud_node/points
```

#### Step 3: Start the HTTP Stream

Open Terminal 2:

```bash
python3 scripts/stream_kiss.py --max-scans 1200
```

The reported run stopped at 270 matched poses.

**Note:** The requested maximum scan count and the number of matched poses are different quantities. The reported experiment did not process all 1,200 requested scans into matched poses.

---

### Option B: Local Newer College ROS Bag Replay

This workflow uses locally downloaded Newer College ROS bags rather than HTTP streaming.

#### Step 1: Download the Dataset

Download the Newer College dataset from:

[Newer College Dataset — Hugging Face](https://huggingface.co/datasets/ori-drs/newer_college_dataset)

Obtain the following:
- ROS bag files for `01_short_experiment`.
- `ground_truth/registered_poses.csv`.

Organize the downloaded data under:

```text
~/ncd/
├── bags/
│   ├── part...
│   └── ...
└── ground_truth/
    └── registered_poses.csv
```

#### Step 2: Install Evaluation Dependencies

Create a Python virtual environment:

```bash
python3 -m venv ~/venv

~/venv/bin/pip install rosbags evo
```

Convert the dataset bags using the provided conversion script:

```bash
./scripts/convert_bags.sh
```

#### Step 3: Start KISS-ICP

Open Terminal 1:

```bash
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

ros2 launch kiss_icp odometry.launch.py \
    topic:=/os1_cloud_node/points
```

#### Step 4: Record Odometry

Open Terminal 2:

```bash
cd ~/ncd

source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

ros2 bag record -o run_default /kiss/odometry
```

#### Step 5: Replay the Dataset

Open Terminal 3:

```bash
cd ~/ncd

source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

for b in bags/part*; do
    ros2 bag play "$b"
done
```

This workflow records KISS-ICP odometry while replaying the locally available dataset segments.

#### Step 6: Evaluate the Results

Activate the evaluation environment:

```bash
source ~/venv/bin/activate
```

Run the Newer College evaluation script:

```bash
python3 scripts/evaluate_ncd.py \
    registered_poses.csv \
    kiss_odometry.tum
```

For additional trajectory evaluation using EVO:

```bash
evo_ape tum gt.tum kiss_aligned.tum -a

evo_rpe tum gt.tum kiss_aligned.tum \
    --delta 10 \
    --delta_unit m \
    --all_pairs
```

The commands above assume that the corresponding ground-truth and aligned trajectory files have already been prepared.

Alternatively, use the provided evaluation script for local bag runs:

```bash
cd ~/ncd

source ~/venv/bin/activate

/path/to/this/repo/scripts/run_eval.sh run_default
```

Replace `/path/to/this/repo` with the actual repository path.

---

### Option C: KITTI Sequence 04 — Baseline and Voxel-Size Ablation

The KITTI experiments evaluate the baseline KISS-ICP configuration and compare it with a modified voxel-size configuration.

#### Step 1: Run the Baseline

From the repository root:

```bash
scripts/run.sh 04 recorded
```

This generates the baseline trajectory:

```text
results/04/recorded.tum
```

Evaluate the trajectory:

```bash
python3 scripts/evaluate.py 04 results/04/recorded.tum
```

To display the evaluation output vertically:

```bash
python3 scripts/evaluate.py 04 results/04/recorded.tum \
    | tr -s ' ' '\n'
```

**Baseline results:**

- Scans: 271
- ATE RMSE: 0.2432 m
- RPE: 0.0245 m
- KITTI translational error: 0.3853%
- Runtime: 83.0 ms/scan

#### Step 2: Run the Voxel-Size Ablation (Part 6)

Run the same sequence with a modified voxel size of 2.0 m:

```bash
scripts/run.sh 04 recorded_voxel_2.0 \
    mapping.voxel_size=2.0
```

The generated trajectory is:

```text
results/04/recorded_voxel_2.0.tum
```

Evaluate the modified configuration:

```bash
python3 scripts/evaluate.py 04 \
    results/04/recorded_voxel_2.0.tum
```

Or:

```bash
python3 scripts/evaluate.py 04 \
    results/04/recorded_voxel_2.0.tum \
    | tr -s ' ' '\n'
```

**Ablation results:**

- Scans: 271
- ATE RMSE: 0.2798 m
- RPE: 0.0362 m
- KITTI translational error: 0.4269%

---

## 4. Appendix B: Voxel-Size Sweep

An additional experiment investigated the effect of changing the KISS-ICP voxel size on the Newer College dataset.

The tested configuration used a voxel size of 0.50 m.

A parameter file was created at:

```text
/tmp/kiss_voxel_0.5.yaml
```

The parameter file was passed to KISS-ICP using the ROS 2 parameter-file mechanism.

Example:

```bash
ros2 run kiss_icp odometry \
    --ros-args \
    --params-file /tmp/kiss_voxel_0.5.yaml
```

Depending on the launch configuration, the parameter file can alternatively be supplied using:

```bash
config_file:=/path/to/voxel05.yaml
```

**Reported experimental observations:**

| Metric | Result |
|---|---:|
| Voxel size | 0.50 m |
| Processed / reference scans | 255 / 321 |
| Approximate projections | 1,365 |
| Estimated ATE range | ~4.0–5.2 m |

**Status:** Provisional / unverified.

These values are retained as experimental observations and should not be treated as final benchmark results.

---

## 5. Results and Observations

### 5.1 Newer College

The HTTP-streamed experiment demonstrated that KISS-ICP could process streamed Ouster point-cloud data without downloading the entire 98.5 GB ROS bag.

However, the approximately 1.04 Hz sparse scan rate limits direct comparison with full-rate benchmark results.

The voxel-size experiment also suggests that parameter selection should be evaluated carefully, but further reproducible testing is required before drawing a definitive conclusion.

### 5.2 KITTI Sequence 04

The baseline configuration achieved:

- ATE RMSE of 0.2432 m.
- RPE of 0.0245 m.
- KITTI translational error of 0.3853%.

Increasing the voxel size to 2.0 m resulted in:

- ATE RMSE increasing from 0.2432 m to 0.2798 m.
- RPE increasing from 0.0245 m to 0.0362 m.
- KITTI translational error increasing from 0.3853% to 0.4269%.

This indicates that the modified voxel-size configuration produced slightly higher trajectory errors than the default baseline in this experiment.

---

## 6. Repository Structure

The following is a conceptual overview of the relevant files and directories:

```text
repository/
├── config/
│   └── shm.xml
├── scripts/
│   ├── stream_kiss.py
│   ├── convert_bags.sh
│   ├── evaluate_ncd.py
│   ├── run_eval.sh
│   ├── run.sh
│   └── evaluate.py
├── results/
│   └── 04/
│       ├── recorded.tum
│       └── recorded_voxel_2.0.tum
├── README.md
└── ...
```

The actual repository may contain additional files and directories.

---

## 7. References

1. [KISS-ICP — Official GitHub Repository](https://github.com/PRBonn/kiss-icp)
2. [Newer College Dataset — Hugging Face](https://huggingface.co/datasets/ori-drs/newer_college_dataset)
3. [EVO — Python Package for Trajectory Evaluation](https://github.com/MichaelGrupp/evo)
4. [ROS 2 Humble Documentation](https://docs.ros.org/en/humble/)

---

## 8. Reproducibility Notes

- The KISS-ICP source code was checked out at commit `1ffa7d7512f10bfc8b1185095011fa31184019e3`.
- The Newer College HTTP-streaming experiment used sparse scans rather than the complete original ROS bag.
- The KITTI Sequence 04 baseline was evaluated using the provided trajectory evaluation workflow and documented in `recording.mp4`.
- The KITTI voxel-size ablation used `mapping.voxel_size=2.0`.
- The Appendix B Newer College voxel-size sweep remains provisional and requires further verification.
- Runtime measurements are reported only for the KITTI baseline where available.

**Author:** Tsion Kinde  
**Student ID:** UGR/2656/16  
**Institution:** Addis Ababa University  
**Curriculum Item:** Combination 5 — KISS-ICP and FAST-LIVO2 Evaluation
