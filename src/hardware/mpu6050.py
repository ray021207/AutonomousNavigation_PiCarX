"""Stationary MPU6050 experiment, no steering/motor calls.

Do not connect until HAT connector, voltage, pins, soldering and I2C address
are verified. Uses an injected SMBus-compatible bus for testability.
"""
import time
from src.localization.yaw import GyroSample


def signed16(high, low):
    value = (high << 8) | low
    return value - 65536 if value & 0x8000 else value


class MPU6050:
    def __init__(self, bus, address=0x68, vertical_axis="z"):
        if address not in (0x68, 0x69) or vertical_axis not in ("x", "y", "z"):
            raise ValueError("Check sensor address and mounting axis")
        self.bus, self.address = bus, address
        self.axis_index = {"x": 0, "y": 2, "z": 4}[vertical_axis]

    def configure(self):
        # Register map: WHO_AM_I 0x75, PWR_MGMT_1 0x6B, GYRO_CONFIG 0x1B.
        if self.bus.read_byte_data(self.address, 0x75) != 0x68:
            raise RuntimeError("Unexpected sensor identity")
        self.bus.write_byte_data(self.address, 0x6B, 0x01)
        time.sleep(0.1)
        self.bus.write_byte_data(self.address, 0x1B, 0x00)
        if self.bus.read_byte_data(self.address, 0x1B) & 0x18:
            raise RuntimeError("Unexpected gyro range")

    def read(self):
        timestamp = time.monotonic()
        values = self.bus.read_i2c_block_data(self.address, 0x43, 6)
        if len(values) != 6:
            raise IOError("Incomplete gyro sample")
        i = self.axis_index
        # +/-250 degrees/s: nominal 131 LSB per degree/s.
        return GyroSample(timestamp, signed16(values[i], values[i + 1]) / 131.0)


def main():
    import argparse
    from smbus2 import SMBus
    from src.localization.yaw import stationary_bias, YawEstimator
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bus", type=int, required=True)
    p.add_argument("--address", type=lambda x: int(x, 0), default=0x68)
    p.add_argument("--axis", required=True, choices=("x", "y", "z"))
    args = p.parse_args()
    with SMBus(args.bus) as bus:
        imu = MPU6050(bus, args.address, args.axis)
        imu.configure()
        print("Keep the robot stationary while calibrating...")
        samples = []
        for _ in range(100):
            samples.append(imu.read())
            time.sleep(0.025)
        bias = stationary_bias(samples)
        print(f"Estimated stationary bias: {bias:.3f} deg/s")
        yaw = YawEstimator(bias=bias)
        try:
            for _ in range(200):
                print(f"Relative yaw: {yaw.update(imu.read()):.2f} deg")
                time.sleep(0.025)
        except KeyboardInterrupt:
            print("Stopped")


if __name__ == "__main__":
    main()
