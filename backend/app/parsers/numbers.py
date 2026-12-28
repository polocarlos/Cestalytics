"""Conversión de números en formato español a enteros."""


def parse_cents(text: str) -> int:
    """Convierte «1.234,56» en 123456."""
    return int(text.replace(".", "").replace(",", ""))


def parse_milli(text: str) -> int:
    """Convierte «0,308» en 308."""
    whole, decimals = text.split(",")
    return int(whole) * 1000 + int(decimals.ljust(3, "0"))


def parse_basis_points(text: str) -> int:
    """Convierte un porcentaje, «7,5» o «21», en 750 o 2100."""
    whole, _, decimals = text.partition(",")
    return int(whole) * 100 + int(decimals.ljust(2, "0"))


def divide_rounding(numerator: int, denominator: int) -> int:
    """Divide dos enteros positivos y redondea al más cercano (el medio, hacia arriba)."""
    return (2 * numerator + denominator) // (2 * denominator)
