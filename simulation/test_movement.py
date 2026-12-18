from src.movement.controller import MovementController
from simulation.simulated_motor import SimulatedMotor

motor = SimulatedMotor()
controller = MovementController(motor)

# Test 1: Normal forward movement
controller.move_forward(20, 100, 0.1)
assert motor.speed == 20

# Test 2: Excessive speed request
controller.move_forward(80, 100, 0.1)
assert motor.speed == 20

# Test 3: Approaching an obstacle
controller.move_forward(20, 30, 0.1)
assert motor.speed == 10

# Test 4: Obstacle too close
controller.move_forward(20, 15, 0.1)
assert motor.speed == 0

# Test 5: Outdated sensor reading
controller.move_forward(20, 100, 1.0)
assert motor.speed == 0

# Test 6: Explicit stop command
controller.move_forward(20, 100, 0.1)
controller.stop()
assert motor.speed == 0

print("\nAll 6 movement tests passed!")

print("\nMotor command history:")

for command in motor.history:
    print(command)