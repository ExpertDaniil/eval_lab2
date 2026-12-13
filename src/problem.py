"""Данные, декодирование, стоимость и проверка маршрутов."""

from dataclasses import dataclass
from math import dist
from typing import NamedTuple

# Разделитель i задаёт возврат на базу после i-й позиции (нумерация с 1).
class Plan(NamedTuple):
    order: tuple[int, ...]
    cuts: frozenset[int]


@dataclass(frozen=True)
class Problem:
    coords: tuple
    demand: tuple
    capacity: int
    distances: tuple
    penalty: float

    @property
    def customers(self):
        return tuple(range(1, len(self.demand)))


def make_problem(data):
    points = data["points"]
    capacity = data["capacity_kg"]
    if len(points) < 3 or [p["id"] for p in points] != list(range(len(points))):
        raise ValueError("Нужны база 0 и минимум две площадки с последовательными ID")
    demand = tuple(p["waste_kg"] for p in points)
    if type(capacity) is not int or capacity <= 0 or demand[0] != 0:
        raise ValueError("Проверьте грузоподъёмность и массу на базе")
    if any(type(w) is not int or not 0 < w <= capacity for w in demand[1:]):
        raise ValueError("Масса на каждой площадке должна быть целой и от 1 до ёмкости")
    coords = tuple((p["x_km"], p["y_km"]) for p in points)
    distances = tuple(tuple(dist(a, b) for b in coords) for a in coords)
    # Отдельная поездка к каждой точке даёт верхнюю границу длины любого плана.
    penalty = 2 * sum(distances[0]) + 1
    return Problem(coords, demand, capacity, distances, penalty)


def split(plan):
    """Фенотип — последовательность непустых рейсов без повторения базы."""
    start = 0
    for end in sorted(plan.cuts):
        yield plan.order[start:end]
        start = end
    yield plan.order[start:]


def repair(problem, plan):
    """Перед первой точкой, вызывающей перегруз, вставляем разделитель."""
    cuts = set(plan.cuts)
    load = 0
    for i, point in enumerate(plan.order):
        if i in cuts or load + problem.demand[point] > problem.capacity:
            cuts.add(i)
            load = 0
        load += problem.demand[point]
    return Plan(plan.order, frozenset(cuts))


def route_stats(problem, route):
    load, km, previous = 0, 0.0, 0
    for point in route:
        load += problem.demand[point]
        km += problem.distances[previous][point]
        previous = point
    return load, km + problem.distances[previous][0]


def validate(problem, plan):
    """Независимая проверка полноты, разделителей и перегрузки перед выдачей."""
    if sorted(plan.order) != list(problem.customers):
        raise ValueError("Каждая площадка должна встречаться ровно один раз")
    if any(not 1 <= i < len(plan.order) for i in plan.cuts):
        raise ValueError("Разделитель вне диапазона")
    for route in split(plan):
        load, _ = route_stats(problem, route)
        if load > problem.capacity:
            raise ValueError(f"Перегруз рейса {route} на {load - problem.capacity} кг")


def evaluate(problem, plan):
    """Операторы сохраняют набор точек. Остаётся учесть перегруз каждого рейса."""
    total, excess = 0.0, 0
    for route in split(plan):
        load, km = route_stats(problem, route)
        total += km
        excess += max(0, load - problem.capacity)
    return total + problem.penalty * excess, excess
