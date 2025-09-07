from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

try:
    from smbus2 import SMBus  # type: ignore
except Exception:
    SMBus = None  # type: ignore

# ---- PCA9685 low-level helpers (inlined from provided test.py) ----
MODE1 = 0x00
MODE2 = 0x01
LED0_ON_L = 0x06
PRE_SCALE = 0xFE

# MODE1 bits
RESTART = 0x80
SLEEP = 0x10
AI = 0x20  # Auto-increment

# MODE2 bits
OUTDRV = 0x04  # Totem pole

_bus = None  # type: ignore
_pca_addr: Optional[int] = None


def _require_bus():
    if _bus is None:  # pragma: no cover
        raise RuntimeError("I2C bus not initialized. Call initialize() first.")
    return _bus


def _require_addr() -> int:
    if _pca_addr is None:  # pragma: no cover
        raise RuntimeError("PCA9685 address unknown. Call initialize() first.")
    return _pca_addr


def find_pca_addr(bus, candidates=(0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x46, 0x31)) -> int:
    for addr in candidates:
        try:
            bus.read_byte_data(addr, MODE1)
            return addr
        except Exception:
            continue
    raise RuntimeError("PCA9685 not found on I2C bus among expected addresses")


def set_mode_defaults(bus, addr: int) -> None:
    oldmode = bus.read_byte_data(addr, MODE1)
    bus.write_byte_data(addr, MODE1, (oldmode & ~RESTART) | SLEEP)
    bus.write_byte_data(addr, MODE2, OUTDRV)
    bus.write_byte_data(addr, MODE1, (oldmode & ~RESTART) | SLEEP | AI)


def set_pwm_freq(bus, addr: int, freq_hz: int) -> None:
    prescaleval = 25000000.0 / (4096.0 * float(freq_hz)) - 1.0
    prescale = int(prescaleval + 0.5)
    oldmode = bus.read_byte_data(addr, MODE1)
    bus.write_byte_data(addr, MODE1, (oldmode & ~RESTART) | SLEEP | AI)
    bus.write_byte_data(addr, PRE_SCALE, prescale)
    bus.write_byte_data(addr, MODE1, (oldmode & ~SLEEP) | AI)
    time.sleep(0.005)
    bus.write_byte_data(addr, MODE1, ((oldmode & ~SLEEP) | RESTART | AI) & 0xFF)


def _write_channel_raw(bus, addr: int, ch: int, on: int, off: int) -> None:
    base = LED0_ON_L + 4 * ch
    bus.write_byte_data(addr, base + 0, on & 0xFF)
    bus.write_byte_data(addr, base + 1, (on >> 8) & 0x0F)
    bus.write_byte_data(addr, base + 2, off & 0xFF)
    bus.write_byte_data(addr, base + 3, (off >> 8) & 0x0F)


def set_channel_pwm(ch: int, duty: int) -> None:
    bus = _require_bus()
    addr = _require_addr()
    duty = max(0, min(4095, int(duty)))
    if duty <= 0:
        base = LED0_ON_L + 4 * ch
        bus.write_byte_data(addr, base + 0, 0)
        bus.write_byte_data(addr, base + 1, 0)
        bus.write_byte_data(addr, base + 2, 0)
        bus.write_byte_data(addr, base + 3, 0x10)  # FULL-OFF
    elif duty >= 4095:
        base = LED0_ON_L + 4 * ch
        bus.write_byte_data(addr, base + 0, 0)
        bus.write_byte_data(addr, base + 1, 0x10)  # FULL-ON
        bus.write_byte_data(addr, base + 2, 0)
        bus.write_byte_data(addr, base + 3, 0)
    else:
        _write_channel_raw(bus, addr, ch, 0, duty)


def set_channel_digital(ch: int, high: bool) -> None:
    set_channel_pwm(ch, 4095 if high else 0)


def initialize(f_pwm_hz: int = 1000, i2c_bus: int = 1) -> None:
    global _bus, _pca_addr
    if SMBus is None:  # pragma: no cover
        raise ImportError("smbus2 is required for drivebase hardware access")
    if _bus is None:
        _bus = SMBus(i2c_bus)
    if _pca_addr is None:
        _pca_addr = find_pca_addr(_bus)
    set_mode_defaults(_bus, _pca_addr)
    set_pwm_freq(_bus, _pca_addr, f_pwm_hz)
    for ch in range(16):
        try:
            set_channel_pwm(ch, 0)
        except Exception:
            pass
    for ch in (2, 3, 12, 13):
        try:
            set_channel_digital(ch, False)
        except Exception:
            pass


@dataclass
class Motor:
    pwm_ch: int
    dir_ch: int
    direction: int = 1
    max_percent: int = 40
    deadband: int = 2

    def set_power(self, power: float | int) -> None:
        try:
            cmd = float(power)
        except Exception:
            raise ValueError("power must be a number")

        effective = cmd * (1 if self.direction >= 0 else -1)
        forward = effective >= 0
        set_channel_digital(self.dir_ch, forward)

        magnitude = abs(effective)
        if magnitude <= self.deadband:
            set_channel_pwm(self.pwm_ch, 0)
            return

        magnitude = min(self.max_percent, magnitude)
        duty = int((magnitude / 100.0) * 4095)
        set_channel_pwm(self.pwm_ch, duty)

    def setPower(self, power: float | int) -> None:
        self.set_power(power)

    @staticmethod
    def percentage_to_12bit(percentage: float | int) -> int:
        p = max(0.0, min(100.0, float(percentage)))
        return int((p / 100.0) * 4095)


class XDrive:
    def __init__(
        self,
        initialize_hw: bool = True,
        pwm_frequency_hz: int = 1000,
        motor_directions: Optional[dict[str, int]] = None,
        i2c_bus: int = 1,
        max_percent: int = 40,
        deadband: int = 2,
    ) -> None:
        if initialize_hw:
            initialize(pwm_frequency_hz, i2c_bus)

        default_dirs = {
            "BackLeft": 1,
            "FrontLeft": 1,
            "BackRight": -1,
            "FrontRight": -1,
        }
        if motor_directions:
            default_dirs.update(motor_directions)

        self.BackLeft = Motor(pwm_ch=1, dir_ch=3, direction=default_dirs["BackLeft"], max_percent=max_percent, deadband=deadband)
        self.FrontLeft = Motor(pwm_ch=0, dir_ch=2, direction=default_dirs["FrontLeft"], max_percent=max_percent, deadband=deadband)
        self.BackRight = Motor(pwm_ch=14, dir_ch=13, direction=default_dirs["BackRight"], max_percent=max_percent, deadband=deadband)
        self.FrontRight = Motor(pwm_ch=15, dir_ch=12, direction=default_dirs["FrontRight"], max_percent=max_percent, deadband=deadband)

        self._motors = [self.BackLeft, self.FrontLeft, self.BackRight, self.FrontRight]

    def setPower(
        self,
        backLeftPower: float | int,
        frontLeftPower: float | int,
        backRightPower: float | int,
        frontRightPower: float | int,
    ) -> None:
        self.BackLeft.set_power(backLeftPower)
        self.FrontLeft.set_power(frontLeftPower)
        self.BackRight.set_power(backRightPower)
        self.FrontRight.set_power(frontRightPower)

    def drive(self, x: float | int, y: float | int, heading_correction: float | int) -> None:
        bl = y - x - heading_correction
        fl = y + x - heading_correction  # Changed + to - for FL
        br = y + x + heading_correction  # Changed - to + for BR
        fr = y - x + heading_correction
        self.setPower(bl, fl, br, fr)

    def all_stop(self) -> None:
        for m in self._motors:
            m.set_power(0)

    def cleanup(self) -> None:
        for ch in range(16):
            try:
                set_channel_pwm(ch, 0)
            except Exception:
                pass
        for ch in (2, 3, 12, 13):
            try:
                set_channel_digital(ch, False)
            except Exception:
                pass


__all__ = ["Motor", "XDrive"]
