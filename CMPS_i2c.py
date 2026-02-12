# MicroPython driver for CMPS12 tilt-compensated digital compass on Raspberry Pi Pico / Pico 2
# Ported from CircuitPython example: github.com/JuliansCastro
# License: MIT

import time


class CalStat:
    CAL_LOW  = 0
    CAL_HIGH = 1
    CAL_MED  = 2


class CMPS12:
    # Registers (same as your original)
    REG_COMMAND         = 0x00  # Command register / Software version
    REG_BEARING255      = 0x01
    REG_BEARING16       = 0x02  # 0..3599 (0.1 degrees)
    REG_PITCH90         = 0x04  # s8
    REG_ROLL90          = 0x05  # s8
    REG_MAGNRAW_X       = 0x06  # s16
    REG_MAGNRAW_Y       = 0x08  # s16
    REG_MAGNRAW_Z       = 0x0A  # s16
    REG_ACCRAW_X        = 0x0C  # s16
    REG_ACCRAW_Y        = 0x0E  # s16
    REG_ACCRAW_Z        = 0x10  # s16
    REG_GYRORAW_X       = 0x12  # s16
    REG_GYRORAW_Y       = 0x14  # s16
    REG_GYRORAW_Z       = 0x16  # s16
    REG_TEMP            = 0x18  # u16 (kept consistent with your original)
    REG_BEARING_BOSCH   = 0x1A  # /16 => degrees
    REG_PITCH16         = 0x1C  # s16 (interpretation varies by firmware)
    REG_CALSTAT         = 0x1E  # calibration status bitfield

    def __init__(self, i2c, address=0x60):
        self.i2c = i2c
        self.address = address

    # ---------- low-level ----------
    def _read(self, register, nbytes):
        self.i2c.writeto(self.address, bytes([register]))
        return self.i2c.readfrom(self.address, nbytes)

    def _read_u8(self, register):
        return self._read(register, 1)[0]

    def _read_u16be(self, register):
        b = self._read(register, 2)
        return (b[0] << 8) | b[1]

    @staticmethod
    def _to_s8(x):
        return x - 256 if x & 0x80 else x

    @staticmethod
    def _to_s16(x):
        return x - 65536 if x & 0x8000 else x

    def _read_s8(self, register):
        return self._to_s8(self._read_u8(register))

    def _read_s16be(self, register):
        return self._to_s16(self._read_u16be(register))

    def _write_u8(self, register, value):
        self.i2c.writeto(self.address, bytes([register, value & 0xFF]))

    def _command(self, cmd, delay_ms=20):
        # Spec-style: write command byte to command register 0x00
        self._write_u8(self.REG_COMMAND, cmd)
        time.sleep_ms(delay_ms)

    def begin(self):
        # version lives at REG_COMMAND when read
        return self._read_u8(self.REG_COMMAND) == 5

    # ---------- measurements ----------
    def get_bearing_360(self):
        return self._read_u16be(self.REG_BEARING16) / 10.0

    def get_pitch_90(self):
        return self._read_s8(self.REG_PITCH90)

    def get_roll_90(self):
        return self._read_s8(self.REG_ROLL90)

    def get_pitch_180(self):
        # Treat as signed 16-bit (you can scale if your firmware uses tenths)
        return self._read_s16be(self.REG_PITCH16)

    def get_mag_raw(self):
        return (
            self._read_s16be(self.REG_MAGNRAW_X),
            self._read_s16be(self.REG_MAGNRAW_Y),
            self._read_s16be(self.REG_MAGNRAW_Z),
        )

    def get_acc_raw(self):
        return (
            self._read_s16be(self.REG_ACCRAW_X),
            self._read_s16be(self.REG_ACCRAW_Y),
            self._read_s16be(self.REG_ACCRAW_Z),
        )

    def get_gyro_raw(self):
        return (
            self._read_s16be(self.REG_GYRORAW_X),
            self._read_s16be(self.REG_GYRORAW_Y),
            self._read_s16be(self.REG_GYRORAW_Z),
        )

    def get_bearing_bosch_BNO055(self):
        return self._read_u16be(self.REG_BEARING_BOSCH) / 16.0

    def get_temp(self):
        return self._read_u16be(self.REG_TEMP)

    # ---------- calibration status ----------
    def get_cal_stat_raw(self):
        return self._read_u8(self.REG_CALSTAT)

    def get_cal_stat(self):
        cal = self.get_cal_stat_raw()
        if cal == 0xFF:
            return CalStat.CAL_HIGH
        cal_sys = cal >> 6
        cal_mag = cal & 0x03
        if (cal_sys == 0) or (cal_mag == 0):
            return CalStat.CAL_LOW
        return CalStat.CAL_MED

    # ---------- calibration commands ----------
    def store_cal(self):
        # Standard-style unlock/store sequence written to command reg 0x00
        # (matches common CMPS docs: F0, F5, F6)
        self._command(0xF0)
        self._command(0xF5)
        self._command(0xF6)
        return True

    def erase_cal(self):
        # Standard-style erase sequence (E0, E5, E2)
        self._command(0xE0)
        self._command(0xE5)
        self._command(0xE2)
        return True