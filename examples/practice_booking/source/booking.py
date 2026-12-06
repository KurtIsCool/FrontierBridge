"""Check whether two classroom bookings overlap."""

def bookings_overlap(first: tuple[int, int], second: tuple[int, int]) -> bool:
    first_start, first_end = first
    second_start, second_end = second
    if first_start >= first_end or second_start >= second_end:
        raise ValueError("a booking must end after it starts")
    return first_start <= second_end and second_start <= first_end
