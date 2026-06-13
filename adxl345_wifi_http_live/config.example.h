#pragma once

const char *WIFI_SSID = "TU_WIFI";
const char *WIFI_PASSWORD = "TU_PASSWORD";

const char *VPS_BASE_URL = "https://deteccionanomaliasferroviarias.jmaranguren.work";
const char *VPS_API_KEY = "TU_API_KEY_DEL_VPS";

const char *DEVICE_ID = "esp32-train-01";
const char *SESSION_ID = "live_test_001";

// Set to 0 to let the ESP32 choose automatically.
const int WIFI_CHANNEL = 0;

// 25 samples at 100 Hz = one HTTP POST every 250 ms.
// This keeps latency low without paying the cost of one HTTPS request per sample.
const uint16_t HTTP_BATCH_SIZE = 25;
const uint16_t SAMPLE_RATE_HZ = 100;

// For the current MVP this avoids certificate pinning issues on ESP32.
// Use a pinned CA certificate before treating this as production-grade transport security.
const bool HTTPS_INSECURE = true;
