from datetime import date

from app.services.vat import get_tax_period, infer_rate, solve_vat

SUPER_REDUCED, REDUCED, GENERAL = 400, 1000, 2100


def test_single_rate_applies_to_every_product() -> None:
    assert solve_vat({"pan": 120, "leche": 80}, {SUPER_REDUCED: 200}, {}) == {
        "pan": SUPER_REDUCED,
        "leche": SUPER_REDUCED,
    }


def test_unique_split_proves_every_rate() -> None:
    amounts = {"pan": 120, "carne": 530, "bolsa": 15}
    totals = {SUPER_REDUCED: 120, REDUCED: 530, GENERAL: 15}

    assert solve_vat(amounts, totals, {}) == {
        "pan": SUPER_REDUCED,
        "carne": REDUCED,
        "bolsa": GENERAL,
    }


def test_ambiguous_products_are_left_out() -> None:
    # Pan y queso cuestan lo mismo: no se sabe cuál lleva cada tipo.
    amounts = {"pan": 100, "queso": 100, "carne": 530}
    totals = {SUPER_REDUCED: 100, REDUCED: 630}

    assert solve_vat(amounts, totals, {}) == {"carne": REDUCED}


def test_known_rate_resolves_the_ambiguity() -> None:
    amounts = {"pan": 100, "queso": 100, "carne": 530}
    totals = {SUPER_REDUCED: 100, REDUCED: 630}

    assert solve_vat(amounts, totals, {"pan": SUPER_REDUCED}) == {
        "pan": SUPER_REDUCED,
        "queso": REDUCED,
        "carne": REDUCED,
    }


def test_impossible_splits_have_no_solution() -> None:
    assert solve_vat({"pan": 100, "carne": 530}, {SUPER_REDUCED: 200, REDUCED: 430}, {}) is None
    assert solve_vat({"pan": 100}, {SUPER_REDUCED: 90}, {}) is None
    assert solve_vat({"pan": 100, "carne": 530}, {400: 100, 1000: 530}, {"pan": 1000}) is None


def test_receipts_beyond_the_limits_are_skipped() -> None:
    four_rates = {0: 100, 500: 100, 1000: 100, 2100: 100}
    assert solve_vat({"a": 100, "b": 100, "c": 100, "d": 100}, four_rates, {}) is None

    huge_totals = {SUPER_REDUCED: 90_000, REDUCED: 90_000, GENERAL: 90_000}
    assert solve_vat({"a": 90_000, "b": 90_000, "c": 90_000}, huge_totals, {}) is None


def test_tax_periods_change_on_the_official_dates() -> None:
    assert get_tax_period(date(2024, 9, 30)) != get_tax_period(date(2024, 10, 1))
    assert get_tax_period(date(2024, 12, 31)) != get_tax_period(date(2025, 1, 1))
    assert get_tax_period(date(2025, 1, 1)) == get_tax_period(date(2026, 12, 31))


def test_infers_the_rate_from_nearby_receipts() -> None:
    evidence = [(date(2025, 2, 1), REDUCED), (date(2025, 5, 1), SUPER_REDUCED)]

    assert infer_rate(evidence, date(2025, 1, 15)) == REDUCED
    assert infer_rate(evidence, date(2025, 6, 1)) == SUPER_REDUCED
    # Entre dos pruebas que se contradicen no se puede saber.
    assert infer_rate(evidence, date(2025, 3, 1)) is None


def test_evidence_from_another_period_is_ignored() -> None:
    assert infer_rate([(date(2024, 12, 1), 200)], date(2025, 1, 15)) is None
    assert infer_rate([], date(2025, 1, 15)) is None
