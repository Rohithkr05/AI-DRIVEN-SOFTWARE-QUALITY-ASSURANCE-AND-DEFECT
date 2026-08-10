
def process_records(records):
    results = []
    total = 0
    successful = 0
    failed = 0

    for record in records:
        value = record.get("value", 0)
        category = record.get("category", "unknown")

        if value < 0:
            failed += 1
            continue

        if category == "A":
            value = value * 1.15
        elif category == "B":
            value = value * 1.10
        else:
            value = value * 0.95

        if value > 100:
            value = value - 5

        if value > 200:
            value = value * 0.90

        if value >= 50:
            successful += 1
        else:
            failed += 1

        total += value

        results.append({
            "category": category,
            "value": round(value, 2)
        })

    average = total / len(records) if records else 0

    if average > 150:
        status = "HIGH"
    elif average > 75:
        status = "MEDIUM"
    else:
        status = "LOW"

    summary = {
        "total": len(records),
        "successful": successful,
        "failed": failed,
        "average": round(average, 2),
        "status": status
    }

    return results, summary


def validate_results(results):
    valid = []
    invalid = []

    for item in results:
        value = item["value"]

        if value < 0:
            invalid.append(item)
        elif value > 500:
            invalid.append(item)
        else:
            valid.append(item)

    return valid, invalid


def calculate_score(values):
    score = 0

    for value in values:
        if value > 100:
            score += 2
        else:
            score += 1

    return score


def generate_report(summary, score):
    report = []

    if summary["status"] == "HIGH":
        report.append("High processing load detected.")
    elif summary["status"] == "MEDIUM":
        report.append("Moderate processing load detected.")
    else:
        report.append("Low processing load detected.")

    if score > 100:
        report.append("Large number of high-value records detected.")

    if summary["failed"] > summary["successful"]:
        report.append("Failure count is higher than success count.")

    if summary["average"] > 100:
        report.append("Average value requires additional review.")

    return report


def main():
    records = []

    for index in range(60):
        records.append({
            "value": (index * 7) % 250,
            "category": "A" if index % 3 == 0 else "B"
        })

    results, summary = process_records(records)

    valid, invalid = validate_results(results)

    values = [item["value"] for item in valid]

    score = calculate_score(values)

    report = generate_report(summary, score)

    print("Processing Summary")
    print("==================")
    print("Records:", summary["total"])
    print("Successful:", summary["successful"])
    print("Failed:", summary["failed"])
    print("Average:", summary["average"])
    print("Status:", summary["status"])
    print("Valid:", len(valid))
    print("Invalid:", len(invalid))
    print("Score:", score)

    for message in report:
        print("-", message)


if __name__ == "__main__":
    main()
