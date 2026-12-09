import unittest

from game import ACTIONS, ALGORITHMS, Game, make_game, reactive, route_distance, search


def earliest_turn(game):
    """Independent oracle that carries only the reachable cells at each turn."""
    reachable = {game.start}
    for turn in range(game.limit + 1):
        if game.mascot(turn) in reachable:
            return turn
        reachable = {
            (row + dr, col + dc)
            for row, col in reachable
            for dr, dc in ACTIONS
            if game.open(row + dr, col + dc)
        }
    return None


class GameTests(unittest.TestCase):
    def check_paths(self, game, expected):
        results = [search(game, method) for method in ALGORITHMS]
        self.assertEqual(results[0], results[1])
        for result in results:
            self.assertEqual(result.turn, expected)
            if expected is None:
                self.assertEqual(result.path, ())
                continue
            self.assertEqual(result.path[0], (*game.start, 0))
            self.assertEqual(result.path[-1], (*game.mascot(expected), expected))
            for (row, col, turn), (nr, nc, nt) in zip(result.path, result.path[1:]):
                self.assertEqual(nt, turn + 1)
                self.assertIn((nr - row, nc - col), ACTIONS)
                self.assertTrue(game.open(nr, nc))

    def test_delivery_at_start(self):
        self.check_paths(Game(3, frozenset(), (0, 0), ((0, 0),), 0), 0)

    def test_wait_is_a_legal_shortest_path(self):
        game = Game(3, frozenset({(1, 0)}), (0, 0), ((1, 1), (0, 0)), 1)
        self.check_paths(game, 1)
        self.assertEqual(search(game, "A*").path, ((0, 0, 0), (0, 0, 1)))

    def test_no_route(self):
        self.check_paths(Game(3, frozenset({(1, 0), (0, 1)}), (0, 0), ((2, 2),), 4), None)

    def test_generated_boards_match_independent_oracle(self):
        for density in (0, 0.30, 0.65):
            for seed in range(12):
                game = make_game(12, density, seed)
                with self.subTest(seed=seed, density=density):
                    self.check_paths(game, earliest_turn(game))

    def test_heuristic_is_consistent_on_grid_steps(self):
        game = make_game(16, 0.30, 23)
        distances = route_distance(game)
        for cell in game.parade:
            self.assertEqual(distances[cell], 0)
        for (row, col), distance in distances.items():
            for dr, dc in ACTIONS:
                nxt = row + dr, col + dc
                if nxt in distances:
                    self.assertLessEqual(distance, 1 + distances[nxt])

    def test_current_position_replanning_example(self):
        game = make_game(16, 0.30, 23)
        self.assertEqual(search(game, "A*").turn, 15)
        self.assertEqual(reactive(game), ())


if __name__ == "__main__":
    unittest.main()
