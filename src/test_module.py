def calculate_total(a, b):
    if a > 0:
        return a + b
    else:
        return b


def main():
    total = calculate_total(10, 20)

    for i in range(5):
        print(i, total)


if __name__ == "__main__":
    main()