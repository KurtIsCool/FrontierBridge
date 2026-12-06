# Back-to-back classroom bookings

The calendar treats a booking ending at 10:00 as conflicting with a booking
starting at 10:00. End times are exclusive. Bookings that only touch should
not conflict in either order. Keep reporting conflicts when minutes overlap.
Keep raising ValueError when a booking ends at or before its start.

Update booking.py only. Times are integer minutes from midnight.
