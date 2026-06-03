# Firmware

Subproyecto para ESP32 y ADXL345.

## Sketches

- `adxl345_serial/`: lectura basica por USB serie.
- `adxl345_wifi_udp/`: envio UDP local para pruebas rapidas.

## Pinout Actual

```text
ADXL345 VCC -> ESP32 3V3
ADXL345 GND -> ESP32 GND real
ADXL345 SDA -> ESP32 GPIO21
ADXL345 SCL -> ESP32 GPIO22
ADXL345 CS  -> ESP32 GPIO4  en HIGH
ADXL345 SDO -> ESP32 GPIO17 en LOW
Battery 5V  -> ESP32 VIN
Battery GND -> ESP32 GND
```

## Configuracion WiFi UDP

Crear `firmware/.env` con:

```env
WIFI_SSID=...
WIFI_PASSWORD=...
DESTINATION_IP=192.168.1.x
DESTINATION_PORT=5005
WIFI_CHANNEL=0
```

Generar `config.h`:

```bash
cd firmware
python tools/generate_arduino_config.py
```

`config.h` queda ignorado por git.
