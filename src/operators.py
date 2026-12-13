"""Операторы перестановки и разделителей."""

from .problem import Plan, repair


def random_plan(problem, rng):
    order = list(problem.customers)
    rng.shuffle(order)
    return repair(problem, Plan(tuple(order), frozenset()))


def ox(a, b, left, right):
    """Order crossover. Блок [left, right) копируется из первого родителя."""
    n = len(a)
    child = [None] * n
    child[left:right] = a[left:right]
    used = set(a[left:right])
    pos = right % n
    for gene in b[right:] + b[:right]:
        if gene not in used:
            child[pos] = gene
            pos = (pos + 1) % n
    return tuple(child)


def mutate(order, method, i, j):
    genes = list(order)
    if method == "swap":
        genes[i], genes[j] = genes[j], genes[i]
    elif method == "reverse":
        genes[i:j + 1] = reversed(genes[i:j + 1])
    else:
        raise ValueError("Неизвестный тип мутации")
    return tuple(genes)


def offspring(a, b, cfg, method, rng):
    n = len(a.order)
    order, cuts = a.order, set(a.cuts)
    if rng.random() < cfg.crossover_probability:
        i, j = sorted(rng.sample(range(n), 2))
        order = ox(a.order, b.order, i, j + 1)
        # Для каждого промежутка независимо выбираем родителя разделителя.
        cuts = {k for k in range(1, n)
                if k in (a.cuts if rng.random() < 0.5 else b.cuts)}
    if rng.random() < cfg.mutation_probability:
        i, j = sorted(rng.sample(range(n), 2))
        order = mutate(order, method, i, j)
    if rng.random() < cfg.cut_probability:
        cuts.symmetric_difference_update([rng.randrange(1, n)])
    return Plan(order, frozenset(cuts))
