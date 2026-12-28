from app.parsers.numbers import divide_rounding, parse_basis_points, parse_cents, parse_milli


def test_parse_cents() -> None:
    assert parse_cents("0,15") == 15
    assert parse_cents("-5,30") == -530
    assert parse_cents("1.234,56") == 123456


def test_parse_milli() -> None:
    assert parse_milli("0,308") == 308
    assert parse_milli("1,5") == 1500


def test_parse_basis_points() -> None:
    assert parse_basis_points("21") == 2100
    assert parse_basis_points("7,5") == 750


def test_divide_rounding() -> None:
    assert divide_rounding(100, 3) == 33
    assert divide_rounding(5, 2) == 3
