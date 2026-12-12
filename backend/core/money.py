"""Money is whole paise (₹1 = 100 paise), never floating point."""

BASIS_POINTS_IN_WHOLE = 10_000  # 100 basis points = 1%


def share_of(amount_paise: int, basis_points: int) -> int:
    """A percentage of an amount, rounded to the nearest paisa (half a paisa rounds up)."""
    return (amount_paise * basis_points + BASIS_POINTS_IN_WHOLE // 2) // BASIS_POINTS_IN_WHOLE


def rupees(amount_paise: int) -> str:
    """₹1,23,456 or ₹499.50: grouped the Indian way."""
    whole, fraction = divmod(amount_paise, 100)
    digits = str(whole)
    head, tail = digits[:-3], digits[-3:]
    groups = [head[max(end - 2, 0) : end] for end in range(len(head), 0, -2)][::-1]
    text = ",".join([*groups, tail])
    return f"₹{text}" + (f".{fraction:02d}" if fraction else "")
