class SimulatedMotor:

    def __init__(self):
        self.speed = 0
        self.history = []

    def forward(self, speed):
        self.speed = speed
        self.history.append(("FORWARD", speed))

        print(f"Motor running forward at speed {speed}")

    def stop(self):
        self.speed = 0
        self.history.append(("STOP", 0))

        print("Motor stopped")