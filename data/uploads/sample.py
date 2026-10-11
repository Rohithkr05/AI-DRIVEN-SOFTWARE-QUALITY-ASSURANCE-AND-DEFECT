import math
import random


def calculate_score(values):
    total = 0

    for value in values:
        if value > 90:
            total += value * 1.2
        elif value > 70:
            total += value * 1.1
        elif value > 50:
            total += value
        else:
            total += value * 0.8

    return total / len(values)


def classify_score(score):
    if score >= 90:
        return "Excellent"
    elif score >= 75:
        return "Good"
    elif score >= 60:
        return "Average"
    elif score >= 40:
        return "Poor"
    else:
        return "Very Poor"


def generate_values(count):
    values = []

    for i in range(count):
        number = random.randint(10, 100)

        if number % 2 == 0:
            number += 5
        else:
            number -= 3

        if number < 10:
            number = 10

        values.append(number)

    return values


def process_data(data):
    results = []

    for value in data:
        if value > 80:
            result = value * 2
        elif value > 60:
            result = value * 1.5
        elif value > 40:
            result = value * 1.2
        else:
            result = value

        if result > 150:
            result -= 10

        results.append(result)

    return results


def main():
    data = generate_values(25)

    score = calculate_score(data)

    category = classify_score(score)

    processed = process_data(data)

    maximum = max(processed)
    minimum = min(processed)
    average = sum(processed) / len(processed)

    print("Generated Data:", data)
    print("Score:", round(score, 2))
    print("Category:", category)
    print("Maximum:", maximum)
    print("Minimum:", minimum)
    print("Average:", round(average, 2))

    if average > 100:
        print("Performance is high")
    elif average > 70:
        print("Performance is moderate")
    else:
        print("Performance is low")


if __name__ == "__main__":
    main()