"""Estadística para bandejas de peso variable.

El ticket da el importe de la bandeja, pero no su peso. Se supone que las
bandejas de un producto pesan parecido, y se estudia su importe habitual.

Los cálculos usan el logaritmo del importe, para medir diferencias en
porcentaje, y la t de Student, adecuada cuando hay pocas compras.
"""

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from statistics import mean, median, stdev, variance

from app.services.price_formats import number_formats

MIN_PURCHASES = 5
MAX_PURCHASES = 10
# Entre muchas bandejas, alguna repite el importe de la anterior por casualidad.
MAX_REPEATED_SHARE = 0.05

# Valores de la t de Student para un intervalo del 80 %, según el número de compras.
T_INTERVAL_80 = {5: 1.533, 6: 1.476, 7: 1.440, 8: 1.415, 9: 1.397, 10: 1.383}
# Valores para una significación del 1 % (bilateral), según el tamaño de cada grupo.
T_CHANGE_1 = {5: 3.355, 6: 3.169, 7: 3.055, 8: 2.977, 9: 2.921, 10: 2.878}


@dataclass(frozen=True)
class PriceObservation:
    purchased_at: datetime
    store_id: int
    price_cents: int


@dataclass(frozen=True)
class TypicalPrice:
    median_cents: int
    # Entre estos importes se espera la próxima compra en 8 de cada 10 casos.
    low_cents: int
    high_cents: int
    purchase_count: int


@dataclass(frozen=True)
class PriceChange:
    percent: float
    is_significant: bool
    # Compras de cada uno de los dos grupos comparados.
    group_size: int


def has_variable_weight(observations: Sequence[PriceObservation]) -> bool:
    """Indica si el producto se comporta como una bandeja de peso variable.

    observations: compras ordenadas por fecha.
    """
    formats = number_formats([observation.price_cents for observation in observations])
    price_by_visit: dict[tuple[object, int, int], int] = {}
    for observation in observations:
        # Una lata y un paquete en el mismo ticket no son dos bandejas.
        format_number = formats[observation.price_cents]
        visit = (observation.purchased_at.date(), observation.store_id, format_number)
        first_price = price_by_visit.setdefault(visit, observation.price_cents)
        if first_price != observation.price_cents:
            return True

    # Se mira el formato más comprado.
    counts = Counter(formats[observation.price_cents] for observation in observations)
    usual_format = max(counts, key=lambda number: counts[number], default=0)
    prices = [
        observation.price_cents
        for observation in observations
        if formats[observation.price_cents] == usual_format
    ]
    if len(prices) < MIN_PURCHASES:
        return False
    repeated = sum(previous == current for previous, current in pairwise(prices))
    return repeated <= MAX_REPEATED_SHARE * (len(prices) - 1)


def estimate_typical_price(prices: Sequence[int]) -> TypicalPrice | None:
    """Calcula el importe habitual con las últimas compras, ordenadas por fecha."""
    recent = _keep_positive(prices)[-MAX_PURCHASES:]
    if len(recent) < MIN_PURCHASES:
        return None

    logarithms = [math.log(price) for price in recent]
    center = mean(logarithms)
    margin = T_INTERVAL_80[len(recent)] * stdev(logarithms) * math.sqrt(1 + 1 / len(recent))
    return TypicalPrice(
        median_cents=round(median(recent)),
        low_cents=round(math.exp(center - margin)),
        high_cents=round(math.exp(center + margin)),
        purchase_count=len(recent),
    )


def detect_price_change(prices: Sequence[int]) -> PriceChange | None:
    """Compara las compras más recientes con las inmediatamente anteriores."""
    valid_prices = _keep_positive(prices)
    group_size = min(MAX_PURCHASES, len(valid_prices) // 2)
    if group_size < MIN_PURCHASES:
        return None

    logarithms = [math.log(price) for price in valid_prices]
    recent = logarithms[-group_size:]
    earlier = logarithms[-2 * group_size : -group_size]
    difference = mean(recent) - mean(earlier)
    standard_error = math.sqrt((variance(recent) + variance(earlier)) / group_size)
    return PriceChange(
        percent=round(100 * (math.exp(difference) - 1), 1),
        is_significant=abs(difference) > T_CHANGE_1[group_size] * standard_error,
        group_size=group_size,
    )


def _keep_positive(prices: Sequence[int]) -> list[int]:
    # El logaritmo no existe para un artículo regalado, con importe cero.
    return [price for price in prices if price > 0]
