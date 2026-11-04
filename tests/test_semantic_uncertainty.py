"""Small hand-calculated checks of the bootstrap's inferential units and ties."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'code'))
from analyze_semantic_uncertainty import paired_means, competition_ranks


class ScenarioBootstrapTests(unittest.TestCase):
    def test_shared_draw_preserves_pairing_multiplicity_and_filter(self):
        # Columns are two opposing policies; scenarios 0 and 2 survive filtering.
        values = np.array([[1, 0], [0, 1], [0, 1]])
        keep = np.array([True, False, True])
        samples = np.array([[0, 0, 1], [1, 2, 2], [1, 1, 1], [0, 1, 2]])
        before, after, valid = paired_means(values, keep, samples)
        np.testing.assert_array_equal(valid, [True, True, False, True])
        np.testing.assert_allclose(before, [[2/3, 1/3], [0, 1], [1/3, 2/3]])
        np.testing.assert_allclose(after, [[1, 0], [0, 1], [1/2, 1/2]])
        # A separate after-sample or dropping duplicate scenario IDs breaks this.
        np.testing.assert_allclose(after-before, [[1/3, -1/3], [0, 0], [1/6, -1/6]])

    def test_all_retained_has_zero_paired_shift(self):
        values = np.array([[1, 0], [0, 1], [1, 1]])
        samples = np.random.default_rng(7).integers(0, 3, (100, 3))
        before, after, valid = paired_means(values, np.ones(3, dtype=bool), samples)
        self.assertTrue(valid.all())
        np.testing.assert_array_equal(before, after)

    def test_competition_ranks_skip_places_after_ties(self):
        np.testing.assert_array_equal(competition_ranks(np.array([.9, .9, .7, .1])),
                                      [1, 1, 3, 4])
        np.testing.assert_array_equal(competition_ranks(np.array([[.2, .2], [.1, .3]])),
                                      [[1, 1], [2, 1]])


if __name__ == '__main__':
    unittest.main()
