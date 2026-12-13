"""Сравнение маршрутов сбора отходов для варианта 13."""

import argparse
from dataclasses import replace
import json
from pathlib import Path

from src.algorithm import Config
from src.experiments import LABELS, best_of, run_series, save_results, summarize
from src.problem import make_problem, route_stats, split
from src.visualization import plot_convergence, plot_routes

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="JSON с параметрами эксперимента")
    parser.add_argument("--data", type=Path, help="JSON с координатами и массами")
    parser.add_argument("--seed", type=int, help="Первый seed серии")
    parser.add_argument("--runs", type=int, help="Число запусков на метод")
    parser.add_argument("--out", type=Path, help="Папка для таблиц и графиков")
    args = parser.parse_args()
    cfg_path = args.config or ROOT / "config.json"
    data_path = args.data or ROOT / "data/points.json"
    cfg = Config(**json.loads(cfg_path.read_text(encoding="utf-8")))
    data = json.loads(data_path.read_text(encoding="utf-8"))
    problem = make_problem(data)
    if args.seed is not None:
        cfg = replace(cfg, first_seed=args.seed)
    if args.runs is not None:
        cfg = replace(cfg, runs=args.runs)
    custom = any(x is not None for x in (args.data, args.config, args.seed, args.runs))
    out = args.out or Path("scratch" if custom else "results")
    print(f"Площадок — {len(problem.customers)}, отходов — {sum(problem.demand)} кг.")
    print(f"Запусков на метод — {cfg.runs}, оценок за запуск — {cfg.budget}.")
    results = run_series(problem, cfg)
    save_results(out, data, problem, cfg, results)
    name, seed, best = best_of(results)
    plot_convergence(results, cfg, out)
    plot_routes(problem, best, out)
    for key, series in results.items():
        low, avg, med, sd, high, share = summarize(series)
        print(f"{LABELS[key]:22} | минимум {low:.2f} км | среднее {avg:.2f} км "
              f"| допустимо {share:.1%}")
    print(f"Лучший план — {LABELS[name]}, seed {seed}, {best.history[-1]:.2f} км")
    for route in split(best.plan):
        load, km = route_stats(problem, route)
        print(" → ".join(map(str, (0, *route, 0))), f" | {load} кг | {km:.2f} км")
    print(f"Файлы записаны в {out.resolve()}")


if __name__ == "__main__":
    main()
