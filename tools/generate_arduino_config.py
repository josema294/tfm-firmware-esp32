#!/usr/bin/env python3
import argparse
import pathlib


def parse_env(path):
    values = {}
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def cpp_string(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def main():
    parser = argparse.ArgumentParser(description="Generate Arduino config.h from .env.")
    parser.add_argument("--env", default=".env", help="Path to .env file.")
    parser.add_argument(
        "--output",
        default="adxl345_wifi_udp/config.h",
        help="Path to generated config.h.",
    )
    args = parser.parse_args()

    env_path = pathlib.Path(args.env)
    output_path = pathlib.Path(args.output)
    values = parse_env(env_path)

    required = ["WIFI_SSID", "WIFI_PASSWORD", "DESTINATION_IP"]
    missing = [key for key in required if key not in values or not values[key]]
    if missing:
        raise SystemExit(f"Missing required .env values: {', '.join(missing)}")

    destination_port = int(values.get("DESTINATION_PORT", "5005"))
    wifi_channel = int(values.get("WIFI_CHANNEL", "0"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "\n".join(
            [
                "#pragma once",
                "",
                f'const char *WIFI_SSID = "{cpp_string(values["WIFI_SSID"])}";',
                f'const char *WIFI_PASSWORD = "{cpp_string(values["WIFI_PASSWORD"])}";',
                f'const char *DESTINATION_IP = "{cpp_string(values["DESTINATION_IP"])}";',
                f"const uint16_t DESTINATION_PORT = {destination_port};",
                "",
                "// Set to 0 to let the ESP32 choose automatically.",
                f"const int WIFI_CHANNEL = {wifi_channel};",
                "",
            ]
        )
    )
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
