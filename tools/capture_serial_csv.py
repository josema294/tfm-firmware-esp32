#!/usr/bin/env python3
import argparse
import csv
import pathlib
import sys
import time

import serial


def parse_args():
    parser = argparse.ArgumentParser(
        description="Capture ESP32 serial CSV data from the ADXL345 firmware."
    )
    parser.add_argument("--port", default="/dev/ttyUSB0", help="Serial port path.")
    parser.add_argument("--baud", type=int, default=115200, help="Serial baud rate.")
    parser.add_argument(
        "--output",
        required=True,
        help="Output CSV path, for example data/raw/normal_001.csv.",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=30.0,
        help="Capture duration in seconds.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    output_path = pathlib.Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    deadline = time.monotonic() + args.seconds
    rows_written = 0

    with serial.Serial(args.port, args.baud, timeout=1) as ser:
        # Let the ESP32 reset and start printing the CSV header.
        time.sleep(2)
        ser.reset_input_buffer()

        with output_path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["pc_timestamp_ns", "timestamp_ms", "acc_x_g", "acc_y_g", "acc_z_g"])

            while time.monotonic() < deadline:
                raw_line = ser.readline()
                if not raw_line:
                    continue

                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line or line.startswith("timestamp_ms") or line.startswith("ERROR"):
                    continue

                parts = line.split(",")
                if len(parts) != 4:
                    continue

                try:
                    timestamp_ms = int(parts[0])
                    acc_x = float(parts[1])
                    acc_y = float(parts[2])
                    acc_z = float(parts[3])
                except ValueError:
                    continue

                writer.writerow([time.time_ns(), timestamp_ms, acc_x, acc_y, acc_z])
                rows_written += 1

    print(f"Captured {rows_written} rows into {output_path}")
    if rows_written == 0:
        print("No valid rows captured. Check port, baud rate, and Serial Monitor usage.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
