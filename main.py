from machine import I2C, Pin
import time
from CMPS_i2c import CMPS12

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
sensor = CMPS12(i2c)

print("begin:", sensor.begin())
sensor.erase_cal()

print("calibrating...")
while sensor.get_cal_stat() != 1:
    print(f'{sensor.get_cal_stat_raw():08b}')
    time.sleep(0.5)

sensor.store_cal()

print(f'pitch_90:{sensor.get_pitch_90()}  roll_90:{sensor.get_roll_90()}  pitch_180:{sensor.get_pitch_180()}')
print(f'mag_raw:{sensor.get_mag_raw()}  acc_raw:{sensor.get_acc_raw()}  gyro_raw:{sensor.get_gyro_raw()}')

while True:
    print(f'bearing:{sensor.get_bearing_360()}  pitch:{sensor.get_pitch_90()}  roll:{sensor.get_roll_90()}  temp:{sensor.get_temp()}  bosch:{sensor.get_bearing_bosch_BNO055()}  status:{sensor.get_cal_stat_raw():08b}')
    time.sleep(0.5)