# core/discount_engine.py
# handles all discount and coupon logic

# coupon codes and their discounts
COUPONS = {
    "SAVE10": {"type": "percent", "value": 10},
    "FLAT200": {"type": "flat", "value": 200},
}


def calculate_discount(cart, coupon_code=None):
    subtotal = cart.total()
    discount = 0.0
    breakdown = []

    # rule 1 - if total more than 1000, give 10% off
    if subtotal > 1000:
        d = subtotal * 0.10
        discount += d
        breakdown.append("Order > Rs.1000: -Rs." + str(round(d, 2)) + " (10%)")

    # rule 2 - if any product has qty more than 3, give extra 5% on that item
    for pid, item in cart.items.items():
        if item.quantity > 3:
            d = item.subtotal() * 0.05
            discount += d
            breakdown.append("Qty > 3 for " + pid + ": -Rs." + str(round(d, 2)) + " (5%)")

    # apply coupon if any
    coupon_discount = 0.0
    code = coupon_code or cart.coupon
    if code:
        code = code.upper()
        if code in COUPONS:
            c = COUPONS[code]
            after = subtotal - discount
            if c["type"] == "percent":
                coupon_discount = after * (c["value"] / 100)
                breakdown.append("Coupon " + code + ": -Rs." + str(round(coupon_discount, 2)))
            elif c["type"] == "flat":
                coupon_discount = min(c["value"], after)
                breakdown.append("Coupon " + code + ": -Rs." + str(round(coupon_discount, 2)) + " (flat)")
        else:
            breakdown.append("Coupon " + code + " is invalid, ignoring it")

    total_disc = discount + coupon_discount
    final = max(0.0, subtotal - total_disc)

    return {
        "subtotal": subtotal,
        "discount_amount": total_disc,
        "final_total": final,
        "breakdown": breakdown,
    }
