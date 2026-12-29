"""Meses como «2026-11», que es como los usan los análisis."""


def month_number(month: str) -> int:
    """Convierte el mes en un número consecutivo, para poder restar meses."""
    year, number = month.split("-")
    return int(year) * 12 + int(number) - 1


def format_month(number: int) -> str:
    return f"{number // 12}-{number % 12 + 1:02}"


def list_months(first: str, last: str) -> list[str]:
    """Devuelve todos los meses entre dos dados, ambos incluidos."""
    return [format_month(number) for number in range(month_number(first), month_number(last) + 1)]
