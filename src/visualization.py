"""Построение схемы рейсов и графика сходимости без графического интерфейса."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from .experiments import LABELS
from .problem import route_stats, split


def plot_convergence(results, cfg, out):
    fig, ax = plt.subplots(figsize=(9, 4.7), layout="constrained")
    x = [(g + 1) * cfg.population_size for g in range(cfg.generations)]
    colors = ["#53637C", "#138372", "#138372", "#AF481D", "#AF481D"]
    for (name, series), color in zip(results.items(), colors):
        means = [sum(step) / len(series) for step in zip(*(r.history for r in series.values()))]
        ax.plot(x, means, label=LABELS[name], color=color, lw=2.2,
                linestyle="--" if name.endswith("swap") else "-")
    ax.set(xlabel="Число оценённых планов", ylabel="Средний рекорд, км")
    ax.legend(ncol=2, frameon=False, loc="upper right")
    ax.grid(alpha=0.17)
    fig.savefig(out / "convergence.png", dpi=125)
    plt.close(fig)


def plot_routes(problem, best, out):
    fig, ax = plt.subplots(figsize=(9, 6), layout="constrained")
    palette = ["#116F9B", "#C35318", "#15816D", "#7F49A3", "#9D3556", "#777816"]
    for i, route in enumerate(split(best.plan)):
        color = palette[i % len(palette)]
        load, km = route_stats(problem, route)
        x, y = zip(*(problem.coords[j] for j in (0, *route, 0)))
        ax.plot(x, y, color=color, lw=2, label=f"Рейс {i + 1}   {load} кг · {km:.2f} км")
        for j in route:
            ax.text(*problem.coords[j], str(j), color="white", fontsize=8,
                    weight="bold", ha="center", va="center",
                    bbox=dict(boxstyle="circle,pad=0.32", fc=color, ec="white", lw=1))
    ax.text(*problem.coords[0], "0", ha="center", va="center", color="white", weight="bold",
            bbox=dict(boxstyle="square,pad=0.4", fc="#1E293B", ec="white"))
    ax.set_aspect("equal")
    ax.margins(0.07)
    ax.set(xlabel="Координата X, км", ylabel="Координата Y, км")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(alpha=0.16)
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), frameon=False,
              title=f"База 0 · Всего {best.history[-1]:.2f} км")
    fig.savefig(out / "routes.png", dpi=125, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
