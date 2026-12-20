"""Configuration for Look_Up (Hong Kong offline astronomy dashboard).

Pure Python with zero external imports so it runs unchanged on MicroPython
(Raspberry Pi Pico 2) and CPython (Windows desktop preview).
"""

# Observer location: Hong Kong (Observatory area, UTC+8, no DST)
LOCATION_NAME = "HONG KONG"
LATITUDE = 22.3193
LONGITUDE = 114.1694
TZ_OFFSET_HOURS = 8
TZ_LABEL = "HKT"

# Display selection (reuses shared_pi_core display drivers and profiles)
# Supported built-in driver keys: "epd_ssd16xx", "pi_epd_ssd16xx", "oled_ssd1306", "tk_preview", "pillow", "mock_epd"
# Supported built-in e-Paper profiles: "4in2", "4in26", "3in7", "3in7-land", "2in9", "2in9-land"
DISPLAY_DRIVER = "epd_ssd16xx"
DISPLAY_PROFILE = "4in2"
DISPLAY_ROTATION = 0
FULL_REFRESH_EVERY = 5
AUTO_SLEEP = True

# Pico 2 SPI pin mapping (Waveshare Pico-ePaper HAT standard pinout)
SPI_ID = 1
SPI_BAUDRATE = 4000000
PIN_SCK = 10
PIN_MOSI = 11
PIN_CS = 9
PIN_DC = 8
PIN_RST = 12
PIN_BUSY = 13

# Optional SSD1306 OLED configuration (used only if DISPLAY_DRIVER == "oled_ssd1306")
OLED_I2C_ID = 0
OLED_SCL = 1
OLED_SDA = 0
OLED_ADDR = 0x3C
OLED_WIDTH = 128
OLED_HEIGHT = 64

# Refresh cadence (5 minutes is gentle on e-Paper panels)
REFRESH_INTERVAL_MS = 300000

# Offline RTC settings
# RTC_SOURCE: "internal" (Pico built-in RTC) or "ds3231" (external I2C RTC module)
RTC_SOURCE = "internal"
RTC_IS_LOCAL = True
DS3231_I2C_ID = 0
DS3231_SCL = 1
DS3231_SDA = 0
DS3231_ADDR = 0x68

# Used only when the Pico internal RTC has not been set yet (year < 2024)
FALLBACK_LOCAL_DATETIME = (2026, 12, 19, 22, 45, 0)
