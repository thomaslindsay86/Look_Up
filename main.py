"""Raspberry Pi Pico 2 (MicroPython) entrypoint for Look_Up."""

from shared_pi_core.displays.factory import create_display
from shared_pi_core.runtime.clock import make_clock_from_config

import config
from look_up.app import AstroApp


def main():
    clock = make_clock_from_config(config)
    display_kwargs = {
        "rotation": config.DISPLAY_ROTATION,
        "full_refresh_every": config.FULL_REFRESH_EVERY,
        "auto_sleep": config.AUTO_SLEEP,
    }
    if config.DISPLAY_DRIVER == "epd_ssd16xx":
        display_kwargs["spi_id"] = config.SPI_ID
        display_kwargs["baudrate"] = config.SPI_BAUDRATE
        display_kwargs["pin_sck"] = config.PIN_SCK
        display_kwargs["pin_mosi"] = config.PIN_MOSI
        display_kwargs["pin_cs"] = config.PIN_CS
        display_kwargs["pin_dc"] = config.PIN_DC
        display_kwargs["pin_rst"] = config.PIN_RST
        display_kwargs["pin_busy"] = config.PIN_BUSY
    elif config.DISPLAY_DRIVER == "oled_ssd1306":
        display_kwargs["i2c_id"] = config.OLED_I2C_ID
        display_kwargs["pin_scl"] = config.OLED_SCL
        display_kwargs["pin_sda"] = config.OLED_SDA
        display_kwargs["addr"] = config.OLED_ADDR
        display_kwargs["width"] = config.OLED_WIDTH
        display_kwargs["height"] = config.OLED_HEIGHT

    display = create_display(
        config.DISPLAY_DRIVER,
        profile=config.DISPLAY_PROFILE,
        **display_kwargs
    )
    app = AstroApp(
        display=display,
        clock=clock,
        lat_deg=config.LATITUDE,
        lon_deg=config.LONGITUDE,
        tz_offset_hours=config.TZ_OFFSET_HOURS,
        location_name=config.LOCATION_NAME,
        tz_label=config.TZ_LABEL,
        refresh_interval_ms=config.REFRESH_INTERVAL_MS,
    )
    app.run_forever()


if __name__ == "__main__":
    main()
