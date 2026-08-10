# KC1 High-Risk Test Module
# Intentionally complex control flow for model testing

def process_data(data, mode, limit, flag):
    result = 0

    for i in range(limit):
        if mode == 1:
            if data[i] > 100:
                result += data[i]
            elif data[i] > 50:
                result += data[i] * 2
            else:
                result -= data[i]

        elif mode == 2:
            if data[i] % 2 == 0:
                if flag:
                    result += data[i] * 3
                else:
                    result -= data[i]
            else:
                if data[i] > 25:
                    result += data[i]
                else:
                    result -= data[i] * 2

        elif mode == 3:
            if data[i] > 75:
                result += data[i]
            elif data[i] > 40:
                result += data[i] * 2
            elif data[i] > 20:
                result -= data[i]
            else:
                result -= data[i] * 3

        else:
            if flag:
                result += data[i]
            else:
                result -= data[i]

    return result


def validate_data(data):
    valid = True

    for value in data:
        if value < 0:
            valid = False
        elif value > 1000:
            valid = False
        elif value == 0:
            valid = False

    return valid