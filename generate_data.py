"""Создать воспроизводимый учебный район размером 20 × 20 км."""

import argparse
import json
from pathlib import Path
from random import Random


def generate(seed=202613):
    rng = Random(seed)
    cells = [(x, y) for x in range(21) for y in range(21) if (x, y) != (10, 10)]
    points = [{"id": 0, "x_km": 10, "y_km": 10, "waste_kg": 0}]
    for i, (x, y) in enumerate(rng.sample(cells, 20), start=1):
        points.append({"id": i, "x_km": x, "y_km": y,
                       "waste_kg": 100 * rng.randint(6, 20)})
    return {"seed": seed, "capacity_kg": 8000, "points": points}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=202613)
    parser.add_argument("--out", type=Path, default=Path("data/points.json"))
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(generate(args.seed), indent=2) + "\n", encoding="utf-8")
