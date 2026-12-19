"""Extensible display adapter factory wrapping shared_ui_lib drivers.

New displays (tri-color e-Paper, LCD, OLED, custom desktop backends) can be
registered via register_display_factory() without editing app logic.
"""

from shared_ui_lib.drivers.profiles import get_display_profile


def _resolve_dimensions(profile, kwargs):
    if "width" in kwargs and "height" in kwargs:
        return (int(kwargs["width"]), int(kwargs["height"]))
    prof = get_display_profile(profile)
    return (int(prof["width"]), int(prof["height"]))


def _create_epd_ssd16xx(profile="4in2", **kwargs):
    from machine import Pin, SPI
    from shared_ui_lib.drivers.epd_ssd16xx import SSD16xxAdapter
    from shared_ui_lib.drivers.mpy_framebuf import MpySpiBus, make_mpy_mono_fb

    prof = get_display_profile(profile)
    spi = kwargs.get("spi")
    if spi is None:
        spi = SPI(
            int(kwargs.get("spi_id", 1)),
            baudrate=int(kwargs.get("baudrate", 4000000)),
            polarity=0,
            phase=0,
            sck=Pin(int(kwargs.get("pin_sck", 10))),
            mosi=Pin(int(kwargs.get("pin_mosi", 11))),
        )
    bus = kwargs.get("bus")
    if bus is None:
        bus = MpySpiBus(
            spi,
            cs=Pin(int(kwargs.get("pin_cs", 9)), Pin.OUT, value=1),
            dc=Pin(int(kwargs.get("pin_dc", 8)), Pin.OUT, value=0),
            rst=Pin(int(kwargs.get("pin_rst", 12)), Pin.OUT, value=1),
            busy=Pin(int(kwargs.get("pin_busy", 13)), Pin.IN),
        )
    return SSD16xxAdapter(
        bus,
        prof,
        rotation=int(kwargs.get("rotation", 0)),
        full_refresh_every=int(kwargs.get("full_refresh_every", 5)),
        auto_sleep=bool(kwargs.get("auto_sleep", True)),
        fb_backend=kwargs.get("fb_backend", make_mpy_mono_fb),
    )


def _create_oled_ssd1306(profile="4in2", **kwargs):
    from machine import I2C, Pin
    from shared_ui_lib.drivers.mpy_framebuf import make_mpy_mono_fb
    from shared_ui_lib.drivers.oled_ssd1306 import SSD1306Adapter

    i2c = kwargs.get("i2c")
    if i2c is None:
        i2c = I2C(
            int(kwargs.get("i2c_id", 0)),
            scl=Pin(int(kwargs.get("pin_scl", 1))),
            sda=Pin(int(kwargs.get("pin_sda", 0))),
        )
    return SSD1306Adapter(
        i2c=i2c,
        addr=int(kwargs.get("addr", 0x3C)),
        width=int(kwargs.get("width", 128)),
        height=int(kwargs.get("height", 64)),
        rotation=int(kwargs.get("rotation", 0)),
        fb_backend=kwargs.get("fb_backend", make_mpy_mono_fb),
    )


def _create_tk_preview(profile="4in2", **kwargs):
    from shared_ui_lib.drivers.tk_preview import TkPreviewAdapter

    w, h = _resolve_dimensions(profile, kwargs)
    return TkPreviewAdapter(
        w,
        h,
        title=kwargs.get("title", "Look_Up - Hong Kong Sky"),
        is_epaper=bool(kwargs.get("is_epaper", True)),
        zoom=int(kwargs.get("zoom", 0)),
        save_path=kwargs.get("save_path"),
        headless=bool(kwargs.get("headless", False)),
        rotation=int(kwargs.get("rotation", 0)),
        on_refresh=kwargs.get("on_refresh"),
        on_quit=kwargs.get("on_quit"),
    )


def _create_pillow(profile="4in2", **kwargs):
    from shared_ui_lib.core.palette import MONO_EPD_PALETTE
    from shared_ui_lib.drivers.cpython_pillow import PillowAdapter

    w, h = _resolve_dimensions(profile, kwargs)
    return PillowAdapter(
        w,
        h,
        mode=kwargs.get("mode", "1"),
        palette=kwargs.get("palette", MONO_EPD_PALETTE),
        is_epaper=bool(kwargs.get("is_epaper", True)),
        rotation=int(kwargs.get("rotation", 0)),
        on_show=kwargs.get("on_show"),
    )


def _create_mock_epd(profile="4in2", **kwargs):
    from shared_ui_lib.drivers.bus import MockSpiBus
    from shared_ui_lib.drivers.epd_ssd16xx import SSD16xxAdapter

    prof = get_display_profile(profile)
    bus = kwargs.get("bus")
    if bus is None:
        bus = MockSpiBus()
    return SSD16xxAdapter(
        bus,
        prof,
        rotation=int(kwargs.get("rotation", 0)),
        full_refresh_every=int(kwargs.get("full_refresh_every", 5)),
        auto_sleep=bool(kwargs.get("auto_sleep", True)),
        fb_backend=kwargs.get("fb_backend"),
    )


DISPLAY_FACTORIES = {
    "epd_ssd16xx": _create_epd_ssd16xx,
    "oled_ssd1306": _create_oled_ssd1306,
    "tk_preview": _create_tk_preview,
    "pillow": _create_pillow,
    "mock_epd": _create_mock_epd,
}


def register_display_factory(name, factory_fn):
    """Register a custom display adapter factory under name."""
    key = str(name).strip().lower()
    if not key:
        raise ValueError("Display factory name must be non-empty")
    DISPLAY_FACTORIES[key] = factory_fn


def list_display_factories():
    """Return sorted list of registered display driver names."""
    return sorted(DISPLAY_FACTORIES.keys())


def create_display(driver_name, profile="4in2", **kwargs):
    """Create a DisplayAdapter for driver_name using the requested profile."""
    key = str(driver_name).strip().lower()
    if key not in DISPLAY_FACTORIES:
        valid = ", ".join(list_display_factories())
        raise ValueError("Unknown display driver '%s'. Valid options: %s" % (driver_name, valid))
    return DISPLAY_FACTORIES[key](profile=profile, **kwargs)
