from src.movement.controller import MovementController
from simulation.simulated_motor import SimulatedMotor

motor = SimulatedMotor()
controller = MovementController(motor)

# Actual measurements from our Raspberry Pi experiment
distances = [
    74.88, 75.94, 74.92, 75.73,
    49.06, 74.12, 90.26, 23.30,
    22.76, 84.76, 88.37, 80.24,
    15.82, 19.37
]

try:
    for distance in distances:

        print(f"\nSensor reading: {distance} cm")

        speed = controller.move_forward(
            requested_speed=20,
            distance=distance,
            age_seconds=0.1
        )

        if speed == 0:
            print("Safety stop triggered.")
            break

finally:
    controller.stop()