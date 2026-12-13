"""Одинаковый бюджет для ГА и случайного допустимого поиска."""

from dataclasses import dataclass
from random import Random

from .operators import offspring, random_plan
from .problem import Plan, evaluate, repair, validate


@dataclass(frozen=True)
class Config:
    population_size: int
    generations: int
    tournament_size: int
    crossover_probability: float
    mutation_probability: float
    cut_probability: float
    first_seed: int
    runs: int

    def __post_init__(self):
        if any(type(v) is not int or v < 1 for v in
               (self.population_size, self.generations, self.tournament_size, self.runs)):
            raise ValueError("Размеры и число запусков должны быть положительными целыми")
        if type(self.first_seed) is not int or self.first_seed < 0:
            raise ValueError("Требуется целый неотрицательный seed")
        if self.tournament_size > self.population_size:
            raise ValueError("Турнир больше популяции")
        for p in (self.crossover_probability, self.mutation_probability, self.cut_probability):
            if not 0 <= p <= 1:
                raise ValueError("Вероятность вне диапазона [0, 1]")

    @property
    def budget(self):
        return self.generations * self.population_size


@dataclass
class Result:
    plan: Plan
    history: list
    evaluations: int
    feasible: int


def tournament(pop, rng, size):
    # Каждый элемент популяции — пара (оценка, план).
    candidates = rng.choices(pop, k=size)
    return min(candidates, key=lambda pair: pair[0])[1]


def run(problem, cfg, seed, strategy, mutation=None):
    if strategy not in ("random", "repair", "penalty"):
        raise ValueError("Неизвестный метод")
    if strategy != "random" and mutation not in ("swap", "reverse"):
        raise ValueError("Для ГА требуется выбрать мутацию")
    rng = Random(seed)
    history = []
    evaluations = feasible = 0
    pop = []
    leader = None
    for generation in range(cfg.generations):
        batch = []
        for _ in range(cfg.population_size):
            if generation == 0 or strategy == "random":
                plan = random_plan(problem, rng)
            else:
                a = tournament(pop, rng, cfg.tournament_size)
                b = tournament(pop, rng, cfg.tournament_size)
                plan = offspring(a, b, cfg, mutation, rng)
                if strategy == "repair":
                    plan = repair(problem, plan)
            score, excess = evaluate(problem, plan)
            evaluations += 1
            feasible += int(excess == 0)
            batch.append((score, plan))
            if excess == 0 and (leader is None or score < leader[0]):
                leader = (score, plan)

        # У случайного поиска хранится только рекорд, родители не отбираются.
        if strategy != "random":
            worst = max(range(len(batch)), key=lambda i: batch[i][0])
            if leader[0] < batch[worst][0] and leader not in batch:
                batch[worst] = leader
            pop = batch
        history.append(leader[0])

    validate(problem, leader[1])
    return Result(leader[1], history, evaluations, feasible)
