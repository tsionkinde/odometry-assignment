# KISS-ICP on Newer College 01_short_experiment

<<<<<<< HEAD
Result: ATE 4.45 m RMSE, RPE (10 m) 1.88 m RMSE, KITTI-style error 6.74 %, from 270 poses.
Note: ouster_scan-001.zip holds scattered scans (about one per second), so this does not reproduce the paper's full-rate result.
=======
Status: setup and build done; runs and results not yet added.
>>>>>>> 1caca3b0d275c67081cb008b258c72f0fc160287

## Environment
- Ubuntu 22.04.5 on WSL2, ROS 2 Humble
- KISS-ICP commit 1ffa7d7512f10bfc8b1185095011fa31184019e3 (2026-05-04)
- CMake 3.28.4

## Build
    python3 -m venv ~/cmake_venv && ~/cmake_venv/bin/pip install "cmake==3.28.*"
    mkdir -p ~/cmake-bin && ln -sf ~/cmake_venv/bin/cmake ~/cmake-bin/cmake
    export PATH="$HOME/cmake-bin:$PATH"
    mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
    git clone https://github.com/PRBonn/kiss-icp
    git -C kiss-icp checkout 1ffa7d7512f10bfc8b1185095011fa31184019e3
    cd ~/ros2_ws && source /opt/ros/humble/setup.bash
    colcon build --packages-select kiss_icp

<<<<<<< HEAD
## Run (data is streamed, about 2 GB of traffic)
Both terminals:

    export FASTRTPS_DEFAULT_PROFILES_FILE=/path/to/repo/config/shm.xml
    source ~/ros2_ws/install/setup.bash

Terminal 1:

    ros2 launch kiss_icp odometry.launch.py topic:=/os1_cloud_node/points

Terminal 2 (the reported run used --max-scans 1200 and was stopped after 270 poses):

    python3 scripts/stream_kiss.py --max-scans 1200

## Evaluate
Get ground_truth/registered_poses.csv from https://huggingface.co/datasets/ori-drs/newer_college_dataset

    python3 -m venv ~/venv && ~/venv/bin/pip install evo && source ~/venv/bin/activate
    python3 scripts/evaluate_ncd.py registered_poses.csv kiss_odometry.tum
    evo_ape tum gt.tum kiss_aligned.tum -a
    evo_rpe tum gt.tum kiss_aligned.tum --delta 10 --delta_unit m --all_pairs
=======
## Data (not included)
From https://huggingface.co/datasets/ori-drs/newer_college_dataset get the 2020
01_short_experiment bags and registered_poses.csv into ~/ncd.

    python3 -m venv ~/venv && ~/venv/bin/pip install rosbags evo
    ./scripts/convert_bags.sh

## Run (three terminals, each after `source ~/ros2_ws/install/setup.bash`)
    ros2 launch kiss_icp odometry.launch.py topic:=/os1_cloud_node/points
    cd ~/ncd && ros2 bag record -o run_default /kiss/odometry
    cd ~/ncd && for b in bags/part*; do ros2 bag play $b; done

For the voxel size study add `config_file:=/path/to/voxel05.yaml` to the launch command.

## Evaluate
    cd ~/ncd && source ~/venv/bin/activate
    /path/to/this/repo/scripts/run_eval.sh run_default
>>>>>>> 1caca3b0d275c67081cb008b258c72f0fc160287
