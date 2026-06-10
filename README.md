# Firmware

Subproyecto para ESP32 y ADXL345.

## Sketches

- `adxl345_serial/`: lectura basica por USB serie.
- `adxl345_wifi_udp/`: envio UDP local para pruebas rapidas.
- `adxl345_wifi_http_live/`: envio HTTP por lotes al VPS para inferencia live.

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

## Configuracion WiFi HTTP Live

Copiar el ejemplo:

```bash
cp adxl345_wifi_http_live/config.example.h adxl345_wifi_http_live/config.h
```

Editar:

```cpp
const char *WIFI_SSID = "...";
const char *WIFI_PASSWORD = "...";
const char *VPS_BASE_URL = "https://deteccionanomaliasferroviarias.jmaranguren.work";
const char *VPS_API_KEY = "...";
const char *DEVICE_ID = "esp32-train-01";
const char *SESSION_ID = "live_test_001";
```

El firmware envia lotes a:

```text
POST /api/v1/samples/batch
```

Por defecto usa `HTTP_BATCH_SIZE = 100`, equivalente a un POST por segundo a 100 Hz.
El sketch mantiene el muestreo separado del envio HTTP mediante doble buffer y una
tarea de envio. Si el VPS o la WiFi se bloquean, descarta lotes completos antes que
deformar continuamente el periodo de muestreo.
