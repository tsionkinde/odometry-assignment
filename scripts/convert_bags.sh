#!/usr/bin/env bash
# Convert ROS 1 bags in ~/ncd to ROS 2 bags, keeping only the lidar topic.
set -e
cd ~/ncd; mkdir -p bags; n=1
for f in *.bag; do
  ~/venv/bin/rosbags-convert --src "$f" --dst "$(printf 'bags/part%02d' $n)" --include-topic /os1_cloud_node/points
  n=$((n+1))
done
