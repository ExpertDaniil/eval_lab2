"""Проверки операторов, эксперимента и опубликованных маршрутов."""

import csv
from dataclasses import replace
import json
from math import hypot
from pathlib import Path
from random import Random
import unittest
from unittest.mock import patch

from generate_data import generate
from src.algorithm import Config, run
from src.experiments import METHODS, run_series, summarize
from src.operators import mutate, offspring, ox, random_plan
from src.problem import Plan, evaluate, make_problem, repair, route_stats, split, validate

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data/points.json").read_text(encoding="utf-8"))
PROBLEM = make_problem(DATA)
CFG = Config(**json.loads((ROOT / "config.json").read_text(encoding="utf-8")))
SHORT = replace(CFG, generations=6, runs=2)
ORDER = (20, 11, 15, 8, 1, 2, 12, 5, 3, 18, 9, 19, 16, 7, 17, 13, 10, 14, 4, 6)


class ProblemTests(unittest.TestCase):
    def test_data_reproducible(self):
        self.assertEqual(generate(), DATA)
        self.assertEqual(len(set(PROBLEM.coords)), 21)
        self.assertEqual(sum(PROBLEM.demand), 30200)

    def test_impossible_load(self):
        with self.assertRaises(ValueError):
            make_problem({**DATA, "capacity_kg": 1000})

    def test_round_trip_includes_depot(self):
        load, km = route_stats(PROBLEM, (13,))
        self.assertEqual((load, km), (1100, 10.0))

    def test_examples_from_report(self):
        examples = [
            ((5, 10, 15), [7600, 7700, 7700, 7200], 0),
            ((3, 5, 10, 15), [4700, 2900, 7700, 7700, 7200], 0),
            ((6, 10, 15), [8600, 6700, 7700, 7200], 600),
            ((5, 10, 14), [7600, 7700, 6500, 8400], 400),
        ]
        for cuts, loads, excess in examples:
            plan = Plan(ORDER, frozenset(cuts))
            self.assertEqual([route_stats(PROBLEM, t)[0] for t in split(plan)], loads)
            score, actual = evaluate(PROBLEM, plan)
            self.assertEqual(excess, actual)
            if excess:
                with self.assertRaises(ValueError):
                    validate(PROBLEM, plan)
                self.assertGreater(score, 2 * sum(PROBLEM.distances[0]))
            else:
                validate(PROBLEM, plan)

    def test_broken_chromosomes(self):
        for plan in [Plan(ORDER[:-1], frozenset()), Plan(ORDER + (1,), frozenset()),
                     Plan(ORDER, frozenset({0})), Plan(ORDER, frozenset({20}))]:
            with self.assertRaises(ValueError):
                validate(PROBLEM, plan)

    def test_repair_keeps_order_and_is_idempotent(self):
        bad = Plan(ORDER, frozenset({6, 10, 15}))
        good = repair(PROBLEM, bad)
        validate(PROBLEM, good)
        self.assertEqual(good.order, ORDER)
        self.assertTrue(bad.cuts <= good.cuts)
        self.assertEqual(repair(PROBLEM, good), good)


class OperatorTests(unittest.TestCase):
    def test_ox_wraps_and_skips_copied_points(self):
        a = (1, 2, 3, 4, 5, 6)
        b = (6, 5, 4, 3, 2, 1)
        self.assertEqual(ox(a, b, 1, 4), (5, 2, 3, 4, 1, 6))
        self.assertEqual(ox(a, b, 0, 6), a)

    def test_two_mutations(self):
        a = (1, 2, 3, 4, 5)
        self.assertEqual(mutate(a, "swap", 1, 4), (1, 5, 3, 4, 2))
        self.assertEqual(mutate(a, "reverse", 1, 4), (1, 5, 4, 3, 2))

    def test_random_offspring_preserve_permutation(self):
        rng = Random(23)
        for method in ("swap", "reverse"):
            for _ in range(100):
                a, b = random_plan(PROBLEM, rng), random_plan(PROBLEM, rng)
                child = offspring(a, b, CFG, method, rng)
                self.assertEqual(sorted(child.order), list(PROBLEM.customers))
                self.assertTrue(child.cuts <= set(range(1, 20)))
                validate(PROBLEM, repair(PROBLEM, child))


class ExperimentTests(unittest.TestCase):
    def test_budget_and_elitism(self):
        for params in METHODS.values():
            with patch("src.algorithm.evaluate", wraps=evaluate) as fn:
                r = run(PROBLEM, SHORT, 13, *params)
            self.assertEqual(fn.call_count, SHORT.budget)
            self.assertEqual(r.evaluations, SHORT.budget)
            self.assertEqual(len(r.history), SHORT.generations)
            self.assertEqual(r.history, sorted(r.history, reverse=True))
            self.assertEqual(evaluate(PROBLEM, r.plan), (r.history[-1], 0))
            if params[0] != "penalty":
                self.assertEqual(r.feasible, SHORT.budget)

    def test_reproducible_and_paired(self):
        results = run_series(PROBLEM, SHORT)
        self.assertEqual(results, run_series(PROBLEM, SHORT))
        for seed in range(SHORT.runs):
            self.assertEqual(len({s[seed].history[0] for s in results.values()}), 1)
        self.assertIsNone(summarize({0: results["random"][0]})[3])

    def test_bad_parameters(self):
        for params in ({"generations": 0}, {"runs": -1}, {"cut_probability": 2}):
            with self.assertRaises(ValueError):
                replace(SHORT, **params)

    def test_published_routes_independently(self):
        # Независимый пересчёт всех записанных планов по исходным координатам.
        points = DATA["points"]
        with (ROOT / "results/results.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        pairs = {(r["method"], int(r["seed"])) for r in rows}
        self.assertEqual(len(rows), len(METHODS) * CFG.runs)
        self.assertEqual(pairs, {(m, s) for m in METHODS
                                 for s in range(CFG.first_seed, CFG.first_seed + CFG.runs)})
        for row in rows:
            trips = json.loads(row["routes"])
            self.assertEqual(sorted(p for t in trips for p in t), list(range(1, 21)))
            self.assertEqual(len(trips), int(row["trips"]))
            self.assertEqual(int(row["evaluations"]), CFG.budget)
            length = 0.0
            for trip in trips:
                self.assertTrue(trip)
                self.assertLessEqual(sum(points[i]["waste_kg"] for i in trip), DATA["capacity_kg"])
                for i, j in zip([0] + trip, trip + [0]):
                    length += hypot(points[i]["x_km"] - points[j]["x_km"],
                                    points[i]["y_km"] - points[j]["y_km"])
            self.assertAlmostEqual(length, float(row["km"]), places=9)


if __name__ == "__main__":
    unittest.main()
