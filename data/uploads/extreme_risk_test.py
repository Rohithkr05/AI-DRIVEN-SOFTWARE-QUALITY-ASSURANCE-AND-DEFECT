def extreme_function(x):
    result = 0

    if x > 0:
        if x > 10:
            if x > 20:
                if x > 30:
                    if x > 40:
                        for i in range(10):
                            if i % 2 == 0:
                                if i > 2:
                                    result += i
                                else:
                                    result -= i
                            elif i % 3 == 0:
                                result += i * 2
                            else:
                                result += 1
                    else:
                        result -= 1
                else:
                    result -= 2
            else:
                result -= 3
        else:
            result -= 4
    else:
        result = -1

    for a in range(10):
        for b in range(10):
            if a > b:
                if a % 2 == 0:
                    if b % 2 == 0:
                        result += a + b
                    else:
                        result -= a
                else:
                    result += b

    while result < 100:
        if result % 2 == 0:
            result += 5
        else:
            result += 3

    return result