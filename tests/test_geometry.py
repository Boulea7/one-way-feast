"""Regression tests for the spherical route screen."""
import unittest

from tools.verify import geometry


def screen(*points):
    return geometry([{"lat": lat, "lon": lon} for lat, lon in points])


class TestGeometry(unittest.TestCase):
    def test_short_meridian_backtrack(self):
        result = screen((35, 120), (35.000002, 120), (35.000001, 120))
        self.assertEqual(result["overlap_pairs"], 1)
        self.assertEqual(result["crossing_pairs"], 0)

    def test_centimetre_backtrack_on_long_leg(self):
        for start, end in [(34, 34.9999999), (36, 35.0000001)]:
            with self.subTest(start=start):
                result = screen((start, 120), (35, 120), (end, 120))
                self.assertEqual(result["overlap_pairs"], 1)

    def test_nonadjacent_overlap_in_either_direction(self):
        for start, end in [(3, 1), (1, 3)]:
            with self.subTest(start=start):
                result = screen((0, 0), (0, 2), (1, 2), (0, start), (0, end))
                self.assertEqual(result["overlap_pairs"], 1)
                self.assertEqual(sorted(result["overlaps_first"][0]), [1, 4])
                self.assertEqual(result["crossing_pairs"], 0)

    def test_contacts_without_shared_length(self):
        for points in [
            [(35, 120), (35.000002, 120), (35.000003, 120)],
            [(0, 179), (0, 180), (0, -180), (0, -179)],
            [(0, 0), (0, 2), (1, 1), (0, 1)],
            [(0, 0), (0, 1), (0.000001, 1), (0.000001, 0)],
        ]:
            with self.subTest(points=points):
                result = screen(*points)
                self.assertEqual(result["crossing_pairs"], 0)
                self.assertEqual(result["overlap_pairs"], 0)

    def test_dateline_crossing_keeps_original_leg_numbers(self):
        result = screen((-1, 179), (1, -179), (1, -179), (1, 179), (-1, -179))
        self.assertEqual(result["nonzero_legs"], 3)
        self.assertEqual(result["crossing_pairs"], 1)
        self.assertEqual(sorted(result["crossings_first"][0]), [1, 4])
        self.assertEqual(result["overlap_pairs"], 0)

    def test_polar_and_duplicate_stops(self):
        result = screen((90, 45), (90, -135), (90, -135))
        self.assertEqual(result["nonzero_legs"], 0)
        self.assertEqual(result["crossing_pairs"], 0)
        self.assertEqual(result["overlap_pairs"], 0)

    def test_unsupported_long_arcs(self):
        with self.assertRaisesRegex(ValueError, "Split arcs"):
            screen((0, 0), (0, 180))


if __name__ == "__main__":
    unittest.main()
