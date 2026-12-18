from src.safety.controller import evaluate_distance

test_cases = [
    (100, "CLEAR"),
    (41, "CLEAR"),
    (40, "SLOW"),
    (30, "SLOW"),
    (20, "STOP"),
    (10, "STOP"),
    (0, "STOP"),
    (-2, "STOP"),
    (500, "STOP"),
    (None, "STOP"),
    (float("nan"), "STOP"),
    (float("inf"), "STOP")
]

for distance, expected in test_cases:
    result = evaluate_distance(distance)

    assert result == expected, f"Failed: {distance}"

    print(f"Distance: {distance} | Decision: {result} | PASS")

print("\nAll 12 safety tests passed!")