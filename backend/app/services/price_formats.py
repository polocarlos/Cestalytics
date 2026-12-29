"""Separación de formatos que comparten nombre en el ticket.

Una lata de cerveza y un paquete de seis pueden llamarse igual. Si se mezclan,
comprar la lata parece una bajada de precio enorme.
"""

from collections.abc import Sequence
from itertools import groupby, pairwise

# Un precio que multiplica al anterior por 1,8 o más no se explica con una subida.
MIN_FORMAT_RATIO = 1.8
# Con un salto algo menor hace falta otra señal: que los precios vayan y vengan. Un
# producto que cambia de precio se queda en el nuevo; dos tamaños se alternan.
MIN_ALTERNATING_RATIO = 1.6


def number_formats(prices: Sequence[int]) -> dict[int, int]:
    """Asigna a cada precio el número de su formato, desde 0 para el más barato.

    prices: precios por orden de compra.

    Los saltos se buscan entre los precios ordenados de menor a mayor: una subida
    gradual tiene precios intermedios y no se separa.
    """
    ordered = sorted(set(prices))
    formats = dict.fromkeys(ordered[:1], 0)
    for previous, price in pairwise(ordered):
        formats[price] = formats[previous] + _is_new_format(prices, previous, price)
    return formats


def _is_new_format(prices: Sequence[int], cheaper: int, dearer: int) -> bool:
    ratio = dearer / cheaper if cheaper > 0 else 1.0
    if ratio >= MIN_FORMAT_RATIO:
        return True
    return ratio >= MIN_ALTERNATING_RATIO and _alternate(prices, dearer)


def _alternate(prices: Sequence[int], limit: int) -> bool:
    """Indica si, tras cruzar el límite, los precios vuelven al lado de partida."""
    sides = [side for side, _ in groupby(price >= limit for price in prices)]
    return len(sides) >= 3
