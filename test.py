def process_data(data):
    result = []

    for item in data:
        if item is None:
            continue

        if isinstance(item, int):
            if item > 100:
                if item % 2 == 0:
                    result.append(item * 2)
                else:
                    result.append(item * 3)
            elif item > 50:
                result.append(item + 10)
            else:
                result.append(item - 10)

        elif isinstance(item, str):
            if len(item) > 10:
                if item.startswith("A"):
                    result.append(item.upper())
                else:
                    result.append(item.lower())
            else:
                result.append(item)

        else:
            try:
                value = float(item)
                if value > 0:
                    result.append(value)
                else:
                    result.append(0)
            except:
                result.append(None)

    return result


data = [10, 55, 102, 103, None, "Apple", "Hello World", -5]
output = process_data(data)
print(output)