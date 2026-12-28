#!/usr/bin/env python3
"""Stream Ouster scans from a remote zip into KISS-ICP without saving them.
Writes the estimated trajectory (TUM format) to kiss_odometry.tum."""
import argparse, io, re, sys, time, zipfile
from collections import OrderedDict
import numpy as np
import requests

URL = ("https://huggingface.co/datasets/ori-drs/newer_college_dataset/resolve/main/"
       "2020-ouster-os1-64-realsense/01_short_experiment/raw_format/"
       "ouster_zip_files/ouster_scan-001.zip")
BLOCK = 4 * 1024 * 1024

class RemoteFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos, self.cache = url, 0, OrderedDict()
        self.s = requests.Session()
        self.size = int(self._get(0, 0).headers["Content-Range"].split("/")[1])

    def _get(self, a, b):
        for attempt in range(8):
            try:
                r = self.s.get(self.url, headers={"Range": f"bytes={a}-{b}"}, timeout=60)
                if r.status_code == 206:
                    return r
                err = f"HTTP {r.status_code}"
            except requests.RequestException as e:
                err = str(e)
            print("network problem, retrying:", err)
            time.sleep(3 * (attempt + 1))
        sys.exit("Download failed: " + err)

    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        out = bytearray()
        while self.pos < end:
            k = self.pos // BLOCK
            if k not in self.cache:
                self.cache[k] = self._get(k * BLOCK, min(self.size, (k + 1) * BLOCK) - 1).content
                if len(self.cache) > 4:
                    self.cache.popitem(last=False)
            part = self.cache[k][self.pos - k * BLOCK:end - k * BLOCK]
            out += part
            self.pos += len(part)
        return bytes(out)

def parse_pcd(data):
    head, pos = {}, 0
    while "DATA" not in head:
        nl = data.index(b"\n", pos)
        line = data[pos:nl].decode().split()
        pos = nl + 1
        if line and line[0] != "#":
            head[line[0]] = line[1:]
    if head["DATA"] != ["binary"]:
        sys.exit(f"Unsupported PCD data type: {head['DATA']}")
    counts = head.get("COUNT", ["1"] * len(head["FIELDS"]))
    dtype = []
    for i, (name, size, typ, c) in enumerate(zip(head["FIELDS"], head["SIZE"], head["TYPE"], counts)):
        fmt = "<" + {"F": "f", "U": "u", "I": "i"}[typ] + size
        name = f"pad{i}" if name == "_" else name
        dtype.append((name, fmt) if c == "1" else (name, fmt, int(c)))
    return head["FIELDS"], np.frombuffer(data, np.dtype(dtype), int(head["POINTS"][0]), pos)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--max-scans", type=int, default=0, help="0 = every scan in the zip")
    ap.add_argument("--out", default="kiss_odometry.tum")
    ap.add_argument("--check", action="store_true", help="only inspect the first scan")
    a = ap.parse_args()

    z = zipfile.ZipFile(RemoteFile(a.url))
    scans = []
    for name in z.namelist():
        m = re.search(r"(\d{9,})_(\d+)\.pcd$", name)
        if m:
            scans.append((int(m[1]), int(m[2]), name))
    scans.sort()
    if not scans:
        sys.exit(f"No scans found. First names in zip: {z.namelist()[:5]}")
    if a.max_scans:
        scans = scans[:a.max_scans]
    fields, pts = parse_pcd(z.read(scans[0][2]))
    print(f"scans: {len(scans)}  fields: {fields}  points per scan: {len(pts)}")
    if "t" not in fields:
        print("WARNING: no per-point time field, so motion correction (deskewing) cannot work")
    if a.check:
        return

    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy
    from sensor_msgs.msg import PointCloud2, PointField
    from nav_msgs.msg import Odometry

    rclpy.init()
    node = rclpy.create_node("ncd_streamer")
    pub = node.create_publisher(PointCloud2, "/os1_cloud_node/points", 10)
    got = {}
    node.create_subscription(Odometry, "/kiss/odometry",
        lambda m: got.__setitem__("pose", m.pose.pose),
        QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT))
    print("waiting for KISS-ICP...")
    while pub.get_subscription_count() == 0:
        rclpy.spin_once(node, timeout_sec=0.5)
    time.sleep(2)

    names, done = ["x", "y", "z"] + (["t"] if "t" in fields else []), 0
    with open(a.out, "w") as out:
        for i, (sec, nsec, name) in enumerate(scans):
            _, pts = parse_pcd(z.read(name))
            pts = pts[(pts["x"] != 0) | (pts["y"] != 0) | (pts["z"] != 0)]
            cloud = np.empty(len(pts), dtype=[(n, "<f4" if n == "t" else "<f4") for n in names])
            for n in names:
                cloud[n] = pts[n]
            msg = PointCloud2()
            msg.header.stamp.sec, msg.header.stamp.nanosec = sec, nsec
            msg.header.frame_id = "os1_lidar"
            msg.height, msg.width = 1, len(cloud)
            msg.point_step = cloud.dtype.itemsize
            msg.row_step = msg.point_step * msg.width
            msg.fields = [PointField(name=n, offset=cloud.dtype.fields[n][1], count=1,
                          datatype=PointField.FLOAT32 if n == "t" else PointField.FLOAT32)
                          for n in names]
            msg.data = cloud.tobytes()
            got.clear()
            for attempt in range(2):          # wait for the pose before sending the next scan
                pub.publish(msg)
                limit = time.time() + 5
                while "pose" not in got and time.time() < limit:
                    rclpy.spin_once(node, timeout_sec=0.05)
                if "pose" in got:
                    break
            if "pose" in got:
                p = got.pop("pose")
                q, t = p.orientation, p.position
                out.write(f"{sec}.{nsec:09d} {t.x} {t.y} {t.z} {q.x} {q.y} {q.z} {q.w}\n")
                out.flush()
                done += 1
            if i % 10 == 0:
                print(f"{i + 1}/{len(scans)} scans, {done} poses")
    print(f"finished: {done}/{len(scans)} poses saved to {a.out}")
    rclpy.shutdown()

if __name__ == "__main__":
    main()
