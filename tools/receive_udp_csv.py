#!/usr/bin/env python3
import argparse
import csv
import select
import pathlib
import socket
import sys
import time
import termios
import tty
from contextlib import contextmanager


def parse_args():
    parser = argparse.ArgumentParser(
        description="Receive ESP32 ADXL345 UDP packets and store them as CSV."
    )
    parser.add_argument("--host", default="0.0.0.0", help="Host/interface to bind.")
    parser.add_argument("--port", type=int, default=5005, help="UDP port to bind.")
    parser.add_argument(
        "--output",
        required=True,
        help="Output CSV path, for example data/raw/wifi_test_001.csv.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing output CSV. By default existing files are protected.",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=30.0,
        help="Capture duration in seconds. Ignored when --forever is used.",
    )
    parser.add_argument(
        "--forever",
        action="store_true",
        help="Capture until Ctrl+C.",
    )
    parser.add_argument(
        "--flush-every",
        type=int,
        default=100,
        help="Flush the CSV file every N rows so progress is visible on disk.",
    )
    parser.add_argument(
        "--progress-every",
        type=float,
        default=5.0,
        help="Print capture progress every N seconds.",
    )
    parser.add_argument(
        "--annotate",
        action="store_true",
        help=(
            "Enable non-blocking keyboard annotations. Keys: "
            "e=start anomaly, s=end anomaly, i=start impact, p=start slip, q=stop capture."
        ),
    )
    parser.add_argument(
        "--events-output",
        default=None,
        help="Output CSV for keyboard annotations. Defaults to <output stem>_events.csv when --annotate is used.",
    )
    parser.add_argument(
        "--anomaly-label",
        default="manual_anomaly",
        help="Label used for generic e/s anomaly annotations.",
    )
    return parser.parse_args()


@contextmanager
def raw_terminal(enabled):
    if not enabled:
        yield
        return
    if not sys.stdin.isatty():
        raise RuntimeError("--annotate requires an interactive terminal")
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def read_key():
    readable, _, _ = select.select([sys.stdin], [], [], 0)
    if not readable:
        return None
    return sys.stdin.read(1)


def default_events_path(output_path):
    return output_path.with_name(f"{output_path.stem}_events.csv")


def main():
    args = parse_args()
    output_path = pathlib.Path(args.output)
    events_path = pathlib.Path(args.events_output) if args.events_output else default_events_path(output_path)
    if output_path.exists() and not args.overwrite:
        print(
            f"Refusing to overwrite existing file: {output_path}. "
            "Use --overwrite only when this is intentional.",
            file=sys.stderr,
        )
        return 2
    if args.annotate and events_path.exists() and not args.overwrite:
        print(
            f"Refusing to overwrite existing events file: {events_path}. "
            "Use --overwrite only when this is intentional.",
            file=sys.stderr,
        )
        return 2
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if args.annotate:
        events_path.parent.mkdir(parents=True, exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.host, args.port))
    sock.settimeout(1.0)

    start_time = time.monotonic()
    deadline = None if args.forever else start_time + args.seconds
    next_progress = start_time + args.progress_every
    rows_written = 0
    first_seq = None
    last_seq = None
    last_timestamp_ms = None
    active_label = None

    print(f"Listening on UDP {args.host}:{args.port}")
    if args.forever:
        print("Capture mode: forever. Press Ctrl+C to stop and write summary.")
    else:
        print(f"Capture mode: {args.seconds:g} seconds.")
    if args.annotate:
        print(f"Annotation mode: writing keyboard events to {events_path}")
        print("Keys: e=start generic anomaly, s=end current anomaly, i=start impact, p=start slip, q=stop")

    events_file = events_path.open("w", newline="") if args.annotate else None
    try:
        events_writer = csv.writer(events_file) if events_file else None
        if events_writer:
            events_writer.writerow(
                [
                    "pc_timestamp_ns",
                    "elapsed_s",
                    "event",
                    "label",
                    "last_seq",
                    "last_timestamp_ms",
                    "rows_written",
                ]
            )
            events_file.flush()

        with raw_terminal(args.annotate), output_path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "pc_timestamp_ns",
                    "sender_ip",
                    "seq",
                    "timestamp_ms",
                    "acc_x_g",
                    "acc_y_g",
                    "acc_z_g",
                ]
            )
            f.flush()

            try:
                while deadline is None or time.monotonic() < deadline:
                    now = time.monotonic()
                    if args.annotate:
                        key = read_key()
                        if key:
                            event_time_ns = time.time_ns()
                            elapsed = now - start_time
                            event = None
                            label = active_label
                            if key == "e":
                                active_label = args.anomaly_label
                                event = "start"
                                label = active_label
                            elif key == "i":
                                active_label = "manual_impact"
                                event = "start"
                                label = active_label
                            elif key == "p":
                                active_label = "manual_slip"
                                event = "start"
                                label = active_label
                            elif key == "s":
                                event = "end"
                                label = active_label or args.anomaly_label
                                active_label = None
                            elif key == "q":
                                event = "stop_capture"
                                label = active_label
                            else:
                                event = f"key_{key!r}"

                            if events_writer:
                                events_writer.writerow(
                                    [
                                        event_time_ns,
                                        f"{elapsed:.6f}",
                                        event,
                                        label,
                                        last_seq,
                                        last_timestamp_ms,
                                        rows_written,
                                    ]
                                )
                                events_file.flush()
                            print(
                                f"\nEvent: {event} label={label} elapsed={elapsed:.3f}s "
                                f"last_seq={last_seq}",
                                flush=True,
                            )
                            if key == "q":
                                break

                    if now >= next_progress:
                        elapsed = now - start_time
                        rate = rows_written / elapsed if elapsed > 0 else 0.0
                        print(
                            f"Progress: rows={rows_written} elapsed={elapsed:.1f}s "
                            f"rate={rate:.1f} rows/s last_seq={last_seq}"
                        )
                        next_progress = now + args.progress_every

                    try:
                        payload, address = sock.recvfrom(1024)
                    except socket.timeout:
                        continue

                    line = payload.decode("utf-8", errors="replace").strip()
                    parts = line.split(",")
                    if len(parts) != 5:
                        continue

                    try:
                        seq = int(parts[0])
                        timestamp_ms = int(parts[1])
                        acc_x = float(parts[2])
                        acc_y = float(parts[3])
                        acc_z = float(parts[4])
                    except ValueError:
                        continue

                    if first_seq is None:
                        first_seq = seq
                    last_seq = seq
                    last_timestamp_ms = timestamp_ms

                    writer.writerow(
                        [time.time_ns(), address[0], seq, timestamp_ms, acc_x, acc_y, acc_z]
                    )
                    rows_written += 1
                    if args.flush_every > 0 and rows_written % args.flush_every == 0:
                        f.flush()
            except KeyboardInterrupt:
                print("\nCapture interrupted by user.")
            finally:
                f.flush()
                if events_file:
                    events_file.flush()
    finally:
        if events_file:
            events_file.close()

    sock.close()
    print(f"Captured {rows_written} rows into {output_path}")
    if args.annotate:
        print(f"Annotation events saved into {events_path}")
    if first_seq is not None and last_seq is not None:
        expected = last_seq - first_seq + 1
        lost = expected - rows_written
        print(f"Sequence range: {first_seq}..{last_seq}; estimated lost packets: {lost}")

    if rows_written == 0:
        print("No UDP packets captured. Check ESP32 WiFi config, PC IP, and firewall.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
