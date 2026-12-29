import math
import random
from datetime import datetime, timedelta

from app.services.tray_prices import (
    PriceObservation,
    detect_price_change,
    estimate_typical_price,
    has_variable_weight,
)


def observe(prices: list[int], days_between: int = 7) -> list[PriceObservation]:
    start = datetime(2026, 1, 1, 12)
    return [
        PriceObservation(start + timedelta(days=days_between * index), 1, price)
        for index, price in enumerate(prices)
    ]


def simulate_trays(count: int, average_cents: float, variation: float) -> list[int]:
    return [round(average_cents * math.exp(random.gauss(0, variation))) for _ in range(count)]


def test_prices_that_never_repeat_mean_variable_weight() -> None:
    assert has_variable_weight(observe([510, 498, 530, 471, 505]))


def test_repeated_prices_mean_fixed_price() -> None:
    assert not has_variable_weight(observe([510, 510, 530, 530, 545]))


def test_few_purchases_are_not_enough() -> None:
    assert not has_variable_weight(observe([510, 498, 530, 471]))


def test_two_prices_in_the_same_visit_mean_variable_weight() -> None:
    assert has_variable_weight(observe([510, 498], days_between=0))


def test_typical_price_uses_the_last_ten_purchases() -> None:
    typical = estimate_typical_price([9000, 9000, *[500, 520] * 5])

    assert typical is not None
    assert typical.purchase_count == 10
    assert typical.median_cents == 510
    assert typical.low_cents < 500
    assert typical.high_cents > 520


def test_typical_price_needs_five_purchases() -> None:
    assert estimate_typical_price([500, 510, 520, 530]) is None


def test_about_eight_in_ten_trays_fall_inside_the_range() -> None:
    random.seed(1)
    trials = 2000
    inside = 0
    for _ in range(trials):
        *known, following = simulate_trays(9, average_cents=500, variation=0.09)
        typical = estimate_typical_price(known)
        assert typical is not None
        inside += typical.low_cents <= following <= typical.high_cents

    assert 0.77 < inside / trials < 0.83


def test_false_alarms_are_around_one_percent() -> None:
    random.seed(1)
    trials = 3000
    alarms = 0
    for _ in range(trials):
        change = detect_price_change(simulate_trays(20, average_cents=500, variation=0.09))
        assert change is not None
        alarms += change.is_significant

    assert alarms / trials < 0.02


def test_clear_rise_is_detected() -> None:
    random.seed(1)
    before = simulate_trays(10, average_cents=500, variation=0.04)
    after = simulate_trays(10, average_cents=600, variation=0.04)
    change = detect_price_change(before + after)

    assert change is not None
    assert change.is_significant
    assert 15 < change.percent < 25


def test_change_needs_two_groups_of_five() -> None:
    assert detect_price_change([500] * 9) is None


def test_constant_prices_have_no_change() -> None:
    change = detect_price_change([500] * 10)

    assert change is not None
    assert not change.is_significant


def test_one_repeated_price_among_many_is_a_coincidence() -> None:
    prices = [500 + 7 * (index % 5) for index in range(40)]
    prices[20] = prices[19]

    assert has_variable_weight(observe(prices))
    # En pocas compras no se admite: un precio fijo se repite enseguida.
    assert not has_variable_weight(observe(prices[15:25]))
