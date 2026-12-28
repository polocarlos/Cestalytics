"""Productos de la demo. Los nombres son genéricos y los precios, inventados."""

from dataclasses import dataclass
from enum import Enum, auto

SUPER_REDUCED_VAT = 400
REDUCED_VAT = 1000
GENERAL_VAT = 2100


class SaleType(Enum):
    # Precio fijo por unidad.
    UNIT = auto()
    # Se pesa en caja: el precio es por kilo.
    WEIGHED = auto()
    # Bandeja ya envasada: el precio cambia con su peso, que el ticket no indica.
    TRAY = auto()


@dataclass(frozen=True)
class DemoProduct:
    name: str
    price_cents: int
    vat_bp: int
    # Probabilidad de que esté en una compra.
    frequency: float
    # Cambio de precio aproximado en un año: 0,10 es un 10 % más.
    yearly_change: float = 0.03
    sale_type: SaleType = SaleType.UNIT


DEMO_PRODUCTS = (
    # Fruta y verdura
    DemoProduct("PLATANO", 199, SUPER_REDUCED_VAT, 0.45, 0.05, SaleType.WEIGHED),
    DemoProduct("MANZANA GOLDEN", 215, SUPER_REDUCED_VAT, 0.35, 0.04, SaleType.WEIGHED),
    DemoProduct("TOMATE ENSALADA", 189, SUPER_REDUCED_VAT, 0.40, 0.12, SaleType.WEIGHED),
    DemoProduct("CALABACIN", 169, SUPER_REDUCED_VAT, 0.25, -0.06, SaleType.WEIGHED),
    DemoProduct("LIMON", 210, SUPER_REDUCED_VAT, 0.15, 0.02, SaleType.WEIGHED),
    DemoProduct("LECHUGA", 95, SUPER_REDUCED_VAT, 0.35, 0.05),
    DemoProduct("ZANAHORIA BOLSA", 85, SUPER_REDUCED_VAT, 0.25),
    DemoProduct("PATATA MALLA 3 KG", 395, SUPER_REDUCED_VAT, 0.20, -0.10),
    DemoProduct("CEBOLLA MALLA", 175, SUPER_REDUCED_VAT, 0.20),
    DemoProduct("CHAMPIÑON BANDEJA", 215, SUPER_REDUCED_VAT, 0.25, 0.02, SaleType.TRAY),
    # Pan, leche y huevos
    DemoProduct("BARRA DE PAN", 55, SUPER_REDUCED_VAT, 0.60, 0.05),
    DemoProduct("PAN DE MOLDE", 135, SUPER_REDUCED_VAT, 0.30, 0.04),
    DemoProduct("LECHE ENTERA PACK 6", 534, SUPER_REDUCED_VAT, 0.35, -0.03),
    DemoProduct("12 HUEVOS CAMPEROS", 265, SUPER_REDUCED_VAT, 0.40, 0.18),
    # Carne y pescado
    DemoProduct("PECHUGA POLLO BANDEJA", 545, REDUCED_VAT, 0.55, 0.03, SaleType.TRAY),
    DemoProduct("TERNERA GUISAR", 720, REDUCED_VAT, 0.30, 0.22, SaleType.TRAY),
    DemoProduct("LOMO CERDO FILETES", 410, REDUCED_VAT, 0.25, 0.02, SaleType.TRAY),
    DemoProduct("HAMBURGUESA MIXTA", 330, REDUCED_VAT, 0.20, 0.06),
    DemoProduct("MERLUZA FILETES", 595, REDUCED_VAT, 0.30, 0.05),
    DemoProduct("ATUN CLARO PACK 6", 465, REDUCED_VAT, 0.25, 0.04),
    # Embutidos, quesos y lácteos
    DemoProduct("JAMON COCIDO LONCHAS", 225, REDUCED_VAT, 0.35),
    DemoProduct("QUESO TIERNO LONCHAS", 240, SUPER_REDUCED_VAT, 0.35, 0.03),
    DemoProduct("QUESO RALLADO", 165, SUPER_REDUCED_VAT, 0.20),
    DemoProduct("YOGUR NATURAL X6", 115, REDUCED_VAT, 0.45, 0.05),
    DemoProduct("MANTEQUILLA", 260, REDUCED_VAT, 0.12, 0.10),
    # Despensa
    DemoProduct("ACEITE OLIVA VIRGEN 1L", 875, SUPER_REDUCED_VAT, 0.15, -0.28),
    DemoProduct("ARROZ REDONDO 1 KG", 130, REDUCED_VAT, 0.18, 0.02),
    DemoProduct("MACARRONES 500 G", 85, REDUCED_VAT, 0.25),
    DemoProduct("LENTEJA COCIDA", 75, REDUCED_VAT, 0.22),
    DemoProduct("GARBANZO COCIDO", 75, REDUCED_VAT, 0.22),
    DemoProduct("TOMATE FRITO PACK 3", 140, REDUCED_VAT, 0.28, 0.06),
    DemoProduct("CAFE MOLIDO NATURAL", 295, REDUCED_VAT, 0.25, 0.25),
    DemoProduct("CEREALES INTEGRALES", 185, REDUCED_VAT, 0.18),
    # Dulces, aperitivos y preparados
    DemoProduct("CHOCOLATE NEGRO 72%", 160, REDUCED_VAT, 0.35, 0.24),
    DemoProduct("GALLETAS MARIA", 145, REDUCED_VAT, 0.25),
    DemoProduct("PATATAS FRITAS BOLSA", 120, REDUCED_VAT, 0.25),
    DemoProduct("PIZZA JAMON Y QUESO", 275, REDUCED_VAT, 0.28, 0.04),
    DemoProduct("GAZPACHO 1L", 210, REDUCED_VAT, 0.18, -0.05),
    DemoProduct("HELADO VAINILLA", 250, REDUCED_VAT, 0.12),
    # Bebidas
    DemoProduct("AGUA MINERAL 6L", 85, REDUCED_VAT, 0.25),
    DemoProduct("REFRESCO COLA 2L", 105, GENERAL_VAT, 0.18, 0.04),
    DemoProduct("CERVEZA PACK 6", 285, GENERAL_VAT, 0.18, 0.03),
    # Higiene y hogar
    DemoProduct("GEL DE BAÑO", 175, GENERAL_VAT, 0.12),
    DemoProduct("CHAMPU SUAVE", 195, GENERAL_VAT, 0.10),
    DemoProduct("PAPEL HIGIENICO 12 UN", 420, GENERAL_VAT, 0.15, -0.04),
    DemoProduct("DETERGENTE LIQUIDO", 495, GENERAL_VAT, 0.12),
    DemoProduct("LAVAVAJILLAS A MANO", 110, GENERAL_VAT, 0.12, -0.12),
    DemoProduct("BOLSA PLASTICO", 15, GENERAL_VAT, 0.50, 0),
    # Ninguna regla reconoce este nombre: sirve para probar las correcciones.
    DemoProduct("SURTIDO DE TEMPORADA", 350, REDUCED_VAT, 0.10),
)
