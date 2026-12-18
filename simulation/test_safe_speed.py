from src.safety.controller import safe_forward_speed

test_cases = [
    (20, 100, 0.1, 20),
    (80, 100, 0.1, 20),
    (5, 100, 0.1, 5),
    (20, 30, 0.1, 10),
    (5, 30, 0.1, 5),
    (20, 10, 0.1, 0),
    (20, -2, 0.1, 0),
    (20, 100, 1.0, 0),
    (0, 100, 0.1, 0),
    (-20, 100, 0.1, 0),
    (None, 100, 0.1, 0),
    (float("nan"), 100, 0.1, 0)
]

for requested, distance, age, expected in test_cases:

    result = safe_forward_speed(requested, distance, age)

    assert result == expected, f"Failed: {requested}, {distance}, {age}"

    print(
        f"Requested: {requested} | "
        f"Distance: {distance} | "
        f"Allowed: {result} | PASS"
    )

print("\nAll 12 motor safety tests passed!")