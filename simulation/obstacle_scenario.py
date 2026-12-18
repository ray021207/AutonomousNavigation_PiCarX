from src.safety.controller import safe_forward_speed

requested_speed = 20

# Simulated distance measurements
distances = [100, 70, 45, 35, 24, 18, 10]

for distance in distances:

    allowed_speed = safe_forward_speed(
        requested_speed,
        distance,
        age_seconds=0.1
    )

    print(f"Distance: {distance} cm | Motor speed: {allowed_speed}")

    if allowed_speed == 0:
        print("Safety stop activated!")
        break

print("Simulation finished. Motors stopped.")