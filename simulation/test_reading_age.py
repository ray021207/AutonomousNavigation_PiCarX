from src.safety.controller import evaluate_reading

test_cases = [
    (100, 0.1, "CLEAR"),
    (30, 0.2, "SLOW"),
    (10, 0.1, "STOP"),
    (100, 0.49, "CLEAR"),
    (100, 0.5, "STOP"),
    (100, 1.0, "STOP"),
    (100, -0.1, "STOP"),
    (100, None, "STOP"),
    (100, float("nan"), "STOP"),
    (-2, 0.1, "STOP")
]

for distance, age, expected in test_cases:
    result = evaluate_reading(distance, age)

    assert result == expected, f"Failed: {distance}, {age}"

    print(f"Distance: {distance} | Age: {age}s | {result} | PASS")

print("\nAll 10 freshness tests passed!")