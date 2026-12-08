import random
import unittest

import connect4 as c4


class Connect4Test(unittest.TestCase):
    def test_drop_stacks_from_bottom(self):
        b = c4.new_board()
        self.assertEqual(c4.drop(b, 3, c4.HUMAN), 5)
        self.assertEqual(c4.drop(b, 3, c4.AI), 4)

    def test_full_column_rejected(self):
        b = c4.new_board()
        for _ in range(c4.ROWS):
            c4.drop(b, 0, c4.HUMAN)
        self.assertNotIn(0, c4.valid_columns(b))
        with self.assertRaises(ValueError):
            c4.drop(b, 0, c4.AI)

    def test_detects_all_directions(self):
        for cells in ([(5, 0), (5, 1), (5, 2), (5, 3)],
                      [(5, 0), (4, 0), (3, 0), (2, 0)],
                      [(5, 0), (4, 1), (3, 2), (2, 3)],
                      [(2, 0), (3, 1), (4, 2), (5, 3)]):
            b = c4.new_board()
            for r, c in cells:
                b[r][c] = c4.HUMAN
            self.assertTrue(c4.is_winner(b, c4.HUMAN), cells)
            self.assertFalse(c4.is_winner(b, c4.AI))

    def test_ai_takes_immediate_win(self):
        b = c4.new_board()
        for c in (0, 1, 2):
            c4.drop(b, c, c4.AI)
        c4.drop(b, 0, c4.HUMAN)
        c4.drop(b, 1, c4.HUMAN)
        self.assertEqual(c4.best_move(b, rng=random.Random(0)), 3)

    def test_ai_blocks_threat(self):
        b = c4.new_board()
        for c in (0, 1, 2):
            c4.drop(b, c, c4.HUMAN)
        self.assertEqual(c4.best_move(b, rng=random.Random(0)), 3)


if __name__ == "__main__":
    unittest.main()
