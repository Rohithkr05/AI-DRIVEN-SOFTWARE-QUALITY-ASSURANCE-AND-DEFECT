def calculate_discount(customer_type, amount):
    discount = 0

    if customer_type == "premium":
        if amount > 1000:
            discount = amount * 0.20
        else:
            discount = amount * 0.10

    elif customer_type == "regular":
        if amount > 1000:
            discount = amount * 0.10
        else:
            discount = amount * 0.05

    elif customer_type == "new":
        if amount > 1000:
            discount = amount * 0.05
        else:
            discount = 0

    else:
        discount = 0

    final_amount = amount - discount
    return final_amount


def process_orders(orders):
    results = []

    for order in orders:
        if order["amount"] > 0:
            if order["customer_type"] == "premium":
                results.append(
                    calculate_discount("premium", order["amount"])
                )
            elif order["customer_type"] == "regular":
                results.append(
                    calculate_discount("regular", order["amount"])
                )
            else:
                results.append(
                    calculate_discount("new", order["amount"])
                )

    return results
