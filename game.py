"""Earliest gift delivery to the parade mascot in a turn-based grid game."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
import random

Cell = tuple[int, int]
State = tuple[int, int, int]
STEPS = ((0, 1), (1, 0), (0, -1), (-1, 0))
ACTIONS = (*STEPS, (0, 0))
ALGORITHMS = ("BFS", "Dijkstra", "A*")


@dataclass(frozen=True)
class Game:
    size: int
    walls: frozenset[Cell]
    start: Cell
    parade: tuple[Cell, ...]
    limit: int

    def mascot(self, turn: int) -> Cell:
        return self.parade[turn % len(self.parade)]

    def open(self, row: int, col: int) -> bool:
        return (
            0 <= row < self.size
            and 0 <= col < self.size
            and (row, col) not in self.walls
        )


@dataclass
class Result:
    path: tuple[State, ...]
    popped: int
    peak_frontier: int

    @property
    def turn(self) -> int | None:
        return self.path[-1][2] if self.path else None


def make_game(size: int, density: float, seed: int) -> Game:
    if size < 8 or not 0 <= density <= 1:
        raise ValueError("size must be at least 8 and density must be between 0 and 1")
    rng = random.Random(seed)
    lo, hi = size // 2, size - 2
    loop = (
        [(lo, col) for col in range(lo, hi)]
        + [(row, hi) for row in range(lo, hi)]
        + [(hi, col) for col in range(hi, lo, -1)]
        + [(row, lo) for row in range(hi, lo, -1)]
    )
    offset = rng.randrange(len(loop))
    parade = tuple(loop[offset:] + loop[:offset])
    start = (1, 1)
    reserved = {*parade, start}
    eligible = [
        (row, col)
        for row in range(size)
        for col in range(size)
        if (row, col) not in reserved
    ]
    walls = frozenset(rng.sample(eligible, round(density * len(eligible))))
    return Game(size, walls, start, parade, 2 * size)


def route_distance(game: Game) -> dict[Cell, int]:
    """Minimum number of grid moves to any parade tile, ignoring walls."""
    distances = dict.fromkeys(game.parade, 0)
    frontier = deque(distances)
    while frontier:
        row, col = frontier.popleft()
        distance = distances[row, col] + 1
        for dr, dc in STEPS:
            nr, nc = row + dr, col + dc
            if 0 <= nr < game.size and 0 <= nc < game.size and (nr, nc) not in distances:
                distances[nr, nc] = distance
                frontier.append((nr, nc))
    return distances


def restore(parent: dict[State, State | None], goal: State) -> tuple[State, ...]:
    path = []
    step = goal
    while step is not None:
        path.append(step)
        step = parent[step]
    return tuple(reversed(path))


def search(game: Game, method: str) -> Result:
    if method not in ALGORITHMS:
        raise ValueError(f"unknown method: {method}")
    start = (*game.start, 0)
    parent = {start: None}
    fifo = method == "BFS"
    frontier = deque() if fifo else []
    distances = route_distance(game) if method == "A*" else None
    order = count()

    def push(state: State) -> None:
        if fifo:
            frontier.append(state)
            return
        row, col, turn = state
        estimate = distances[row, col] if distances is not None else 0
        heappush(frontier, (turn + estimate, next(order), state))

    push(start)
    popped = 0
    peak = 1
    while frontier:
        state = frontier.popleft() if fifo else heappop(frontier)[2]
        popped += 1
        row, col, turn = state
        if (row, col) == game.mascot(turn):
            return Result(restore(parent, state), popped, peak)
        if turn == game.limit:
            continue
        for dr, dc in ACTIONS:
            nxt = (row + dr, col + dc, turn + 1)
            if nxt not in parent and game.open(nxt[0], nxt[1]):
                # Every path to this exact state has the same cost: its turn.
                parent[nxt] = state
                push(nxt)
        peak = max(peak, len(frontier))
    return Result((), popped, peak)


def next_step(game: Game, start: Cell, goal: Cell) -> Cell:
    """First move on a spatial BFS path to the mascot's currently visible tile."""
    frontier = deque([start])
    first_step = {start: start}
    while frontier:
        row, col = frontier.popleft()
        if (row, col) == goal:
            return first_step[row, col]
        for dr, dc in STEPS:
            nxt = row + dr, col + dc
            if nxt not in first_step and game.open(*nxt):
                first_step[nxt] = nxt if (row, col) == start else first_step[row, col]
                frontier.append(nxt)
    return start


def reactive(game: Game) -> tuple[State, ...]:
    """Replan each turn using the current mascot position alone."""
    position = game.start
    path = []
    for turn in range(game.limit + 1):
        path.append((*position, turn))
        visible_mascot = game.mascot(turn)
        if position == visible_mascot:
            return tuple(path)
        if turn < game.limit:
            position = next_step(game, position, visible_mascot)
    return ()
