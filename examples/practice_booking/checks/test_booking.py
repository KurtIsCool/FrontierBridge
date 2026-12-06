import unittest

from booking import bookings_overlap


class BookingTests(unittest.TestCase):
    def test_back_to_back(self):
        self.assertFalse(bookings_overlap((540, 600), (600, 660)))

    def test_back_to_back_in_reverse_order(self):
        self.assertFalse(bookings_overlap((600, 660), (540, 600)))

    def test_one_minute_overlap(self):
        self.assertTrue(bookings_overlap((540, 601), (600, 660)))

    def test_contained_booking(self):
        self.assertTrue(bookings_overlap((540, 660), (560, 610)))

    def test_identical_bookings(self):
        self.assertTrue(bookings_overlap((540, 600), (540, 600)))

    def test_gap(self):
        self.assertFalse(bookings_overlap((540, 599), (600, 660)))

    def test_invalid_intervals(self):
        with self.assertRaises(ValueError):
            bookings_overlap((540, 540), (600, 660))
        with self.assertRaises(ValueError):
            bookings_overlap((540, 600), (660, 600))
