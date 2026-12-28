"""Deducción del tipo de IVA de cada producto de un ticket.

El ticket no dice qué IVA lleva cada producto, pero sí cuánto suma cada tipo.
Si un producto tiene el mismo tipo en todos los repartos que cuadran al céntimo,
ese tipo queda demostrado.
"""

from bisect import bisect_right
from collections.abc import Hashable, Mapping, Sequence
from datetime import date

# Fechas en que cambió el IVA de algún alimento. Lo aprendido en un periodo no
# sirve para otro. Fuentes: Reales Decretos-ley 20/2022 y 4/2024.
PERIOD_STARTS = (
    date(2023, 1, 1),
    date(2024, 7, 1),
    date(2024, 10, 1),
    date(2025, 1, 1),
)

MAX_RATES = 3
# Límite de combinaciones de sumas. Mantiene el cálculo en milisegundos y pocos megas.
MAX_STATES = 20_000_000


def get_tax_period(day: date) -> int:
    return bisect_right(PERIOD_STARTS, day)


def solve_vat[Key: Hashable](
    amounts: Mapping[Key, int], totals: Mapping[int, int], known_rates: Mapping[Key, int]
) -> dict[Key, int] | None:
    """Devuelve los productos cuyo tipo es el mismo en todos los repartos posibles.

    amounts: importe de cada producto, en céntimos.
    totals: importe con impuestos de cada tipo, en céntimos.
    known_rates: tipos que se dan por sabidos.

    Devuelve None si ningún reparto cuadra o si el ticket supera los límites.
    """
    total = sum(totals.values())
    if not totals or sum(amounts.values()) != total:
        return None
    if len(totals) == 1:
        only_rate = next(iter(totals))
        return dict.fromkeys(amounts, only_rate)
    if len(totals) > MAX_RATES or min(amounts.values()) < 0 or min(totals.values()) < 0:
        return None

    # Un reparto parcial se resume en cuánto suma cada tipo. El tipo con mayor
    # importe se omite, porque es lo que falta hasta el total. Los otros dos se
    # combinan en un solo número: suma_a + suma_b * (total + 1).
    rates = sorted(totals, key=lambda rate: totals[rate], reverse=True)
    weights = dict(zip(rates, (0, 1, total + 1), strict=False))
    target = sum(totals[rate] * weights[rate] for rate in rates)
    if target > MAX_STATES:
        return None

    products = list(amounts)
    options = [
        [known_rates[product]] if known_rates.get(product) in totals else rates
        for product in products
    ]

    # Un conjunto de sumas se guarda en un entero: el bit N está activo si la
    # suma N es alcanzable. Añadir un producto equivale a desplazar los bits.
    within_target = (1 << (target + 1)) - 1
    reachable = [1]
    for product, product_rates in zip(products, options, strict=True):
        next_sums = 0
        for rate in product_rates:
            next_sums |= reachable[-1] << (amounts[product] * weights[rate])
        reachable.append(next_sums & within_target)

    # Se recorre al revés, solo con las sumas que acaban en el objetivo.
    valid_sums = reachable[-1] & (1 << target)
    if not valid_sums:
        return None

    proven: dict[Key, int] = {}
    for index in range(len(products) - 1, -1, -1):
        product = products[index]
        previous_sums = 0
        possible_rates = []
        for rate in options[index]:
            sums = (valid_sums >> (amounts[product] * weights[rate])) & reachable[index]
            if sums:
                possible_rates.append(rate)
                previous_sums |= sums
        if len(possible_rates) == 1:
            proven[product] = possible_rates[0]
        valid_sums = previous_sums
    return proven


def infer_rate(evidence: Sequence[tuple[date, int]], day: date) -> int | None:
    """Deduce el tipo de un producto a partir de lo demostrado en otros tickets.

    evidence: pares (fecha, tipo) del mismo producto, ordenados por fecha.

    Mira la prueba anterior y la posterior más cercanas del mismo periodo fiscal.
    Si se contradicen, no se puede saber cuál corresponde.
    """
    period = get_tax_period(day)
    same_period = [(when, rate) for when, rate in evidence if get_tax_period(when) == period]
    rates_before = [rate for when, rate in same_period if when <= day]
    rates_after = [rate for when, rate in same_period if when > day]
    nearest_rates = {*rates_before[-1:], *rates_after[:1]}
    return nearest_rates.pop() if len(nearest_rates) == 1 else None
