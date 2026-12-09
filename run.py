"""Run a console demonstration or benchmark the three search methods."""
import argparse
import csv
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from game import ALGORITHMS, make_game, reactive, search

SIZES = (16, 32, 64)
DENSITIES = (0.10, 0.30)
SEEDS = (11, 23, 37, 53, 71)
REPEATS = 7


def demo(size: int, density: float, seed: int) -> None:
    game = make_game(size, density, seed)
    print(f"board={size}x{size}   density={density:.0%}   seed={seed}   limit={game.limit}")
    print(f"{'method':<13}{'turn':>6}{'popped':>9}{'peak':>7}")
    for method in ALGORITHMS:
        result = search(game, method)
        turn = result.turn if result.turn is not None else "FAIL"
        print(f"{method:<13}{turn:>6}{result.popped:>9}{result.peak_frontier:>7}")
    path = reactive(game)
    turn = path[-1][2] if path else "FAIL"
    print(f"{'Reactive':<13}{turn:>6}{'-':>9}{'-':>7}")
    route = search(game, "A*").path
    if route:
        row, col, turn = route[-1]
        print(f"Gift delivered at ({row}, {col}) on turn {turn}.")
    if size <= 24:
        marks = {cell: "#" for cell in game.walls}
        marks.update({cell: "o" for cell in game.parade})
        marks.update({(row, col): "+" for row, col, _ in route})
        marks[game.mascot(0)] = "M"
        marks[game.start] = "S"
        if route:
            marks[route[-1][:2]] = "G"
        print("S=start  M=mascot at turn 0  G=delivery  +=walk  o=parade  #=wall")
        for row in range(size):
            print(" ".join(marks.get((row, col), ".") for col in range(size)))


def benchmark(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    raw_fields = ["size", "density", "seed", "algorithm", "repeat", "time_ns"]
    case_fields = [
        "size", "density", "seed", "algorithm", "turn", "popped",
        "peak_frontier", "median_ms",
    ]
    with (destination / "raw_times.csv").open("w", newline="") as raw_stream, (
        destination / "case_results.csv"
    ).open("w", newline="") as case_stream:
        raw = csv.DictWriter(raw_stream, fieldnames=raw_fields)
        cases = csv.DictWriter(case_stream, fieldnames=case_fields)
        raw.writeheader()
        cases.writeheader()
        for size in SIZES:
            for density in DENSITIES:
                for seed in SEEDS:
                    game = make_game(size, density, seed)
                    inputs = dict(size=size, density=density, seed=seed)
                    warm = {method: search(game, method) for method in ALGORITHMS}
                    assert len({result.turn for result in warm.values()}) == 1
                    samples = {method: [] for method in ALGORITHMS}
                    for repeat in range(REPEATS):
                        offset = repeat % len(ALGORITHMS)
                        for method in ALGORITHMS[offset:] + ALGORITHMS[:offset]:
                            started = perf_counter_ns()
                            result = search(game, method)
                            elapsed = perf_counter_ns() - started
                            assert result == warm[method]
                            samples[method].append(elapsed)
                            raw.writerow(dict(**inputs, algorithm=method, repeat=repeat + 1, time_ns=elapsed))
                    for method, result in warm.items():
                        cases.writerow(dict(
                            **inputs, algorithm=method, turn=result.turn,
                            popped=result.popped, peak_frontier=result.peak_frontier,
                            median_ms=f"{median(samples[method]) / 1_000_000:.6f}",
                        ))
                    print(f"{size}x{size}  density={density:.0%}  seed={seed}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    play = modes.add_parser("demo")
    play.add_argument("--size", type=int, default=16)
    play.add_argument("--density", type=float, default=0.30)
    play.add_argument("--seed", type=int, default=23)
    experiment = modes.add_parser("benchmark")
    experiment.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if args.mode == "demo":
        try:
            demo(args.size, args.density, args.seed)
        except ValueError as error:
            parser.error(str(error))
    else:
        benchmark(args.out)


if __name__ == "__main__":
    main()
