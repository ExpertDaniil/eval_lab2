"""Факторный эксперимент, статистика и экспорт маршрутов."""

import csv
from dataclasses import asdict
import json
from statistics import mean, median, stdev

from .algorithm import run
from .problem import route_stats, split

METHODS = {
    "random": ("random", None),
    "repair_swap": ("repair", "swap"),
    "repair_reverse": ("repair", "reverse"),
    "penalty_swap": ("penalty", "swap"),
    "penalty_reverse": ("penalty", "reverse"),
}
LABELS = {
    "random": "Случайный поиск",
    "repair_swap": "Ремонт + обмен",
    "repair_reverse": "Ремонт + инверсия",
    "penalty_swap": "Штраф + обмен",
    "penalty_reverse": "Штраф + инверсия",
}


def run_series(problem, cfg):
    seeds = range(cfg.first_seed, cfg.first_seed + cfg.runs)
    return {name: {s: run(problem, cfg, s, *params) for s in seeds}
            for name, params in METHODS.items()}


def summarize(series):
    values = [r.history[-1] for r in series.values()]
    deviation = stdev(values) if len(values) > 1 else None
    share = sum(r.feasible for r in series.values()) / sum(r.evaluations for r in series.values())
    return min(values), mean(values), median(values), deviation, max(values), share


def best_of(results):
    return min(((name, seed, r) for name, series in results.items()
                for seed, r in series.items()), key=lambda item: item[2].history[-1])


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def save_results(out, data, problem, cfg, results):
    out.mkdir(exist_ok=True, parents=True)
    for name, obj in (("parameters", asdict(cfg)), ("points", data)):
        (out / f"{name}.json").write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    rows, curves = [], []
    for name, series in results.items():
        for seed, r in series.items():
            routes = list(split(r.plan))
            rows.append([name, seed, r.evaluations, r.feasible, r.history[-1], len(routes),
                         json.dumps(routes)])
        for g in range(cfg.generations):
            values = [r.history[g] for r in series.values()]
            curves.append([name, g, (g + 1) * cfg.population_size, min(values),
                           mean(values), max(values)])
    write_csv(out / "results.csv",
              ["method", "seed", "evaluations", "feasible", "km", "trips", "routes"], rows)
    write_csv(out / "convergence.csv",
              ["method", "generation", "evaluations", "min_km", "mean_km", "max_km"], curves)
    write_csv(out / "summary.csv",
              ["method", "min_km", "mean_km", "median_km", "sample_sd_km", "max_km",
               "feasible_fraction"],
              ([name, *summarize(series)] for name, series in results.items()))
    name, seed, best = best_of(results)
    write_csv(out / "best_routes.csv", ["method", "seed", "trip", "route", "load_kg", "km"],
              ([name, seed, i, " - ".join(map(str, (0, *route, 0))), *route_stats(problem, route)]
               for i, route in enumerate(split(best.plan), 1)))
