"""Local comparison of a manually entered fictional blue-mug price. No remote mode."""
from decimal import Decimal
import re

from inbox import comparison


def read_pence(label):
    while True:
        value = input(label).strip()
        if not value:
            return None
        if re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,2})?", value):
            pence = int(Decimal(value) * 100)
            if pence:
                return pence
        print("Enter £0.01 to £9999.99 using digits and an optional decimal point.")


def show(price, limit):
    diff = comparison(price, limit)
    amount = f"£{abs(diff) // 100}.{abs(diff) % 100:02}"
    if diff == 0:
        return "The stated item price equals your limit."
    direction = "below" if diff > 0 else "above"
    return f"The stated item price is {amount} {direction} your limit."


def main():
    print("Blue mug · Offline comparison · Leave either field blank to stop.")
    print("The price may be invented. The seller, stock and delivery are unverified.")
    price = read_pence("Stated item price in GBP > ")
    if price is None:
        return
    limit = read_pence("Your private limit in GBP > ")
    if limit is None:
        return
    print(show(price, limit))
    print("Final cost is unknown. No enquiry, order or payment was sent.")


if __name__ == "__main__":
    main()
