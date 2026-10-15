import enum


class EstadoPedido(enum.Enum):
    """Enum para representar los estados posibles de un pedido."""
    confirmado = "confirmado"
    autorizado = "autorizado"
    rechazado = "rechazado"


class TipoComida(enum.Enum):
    """Enum para representar los tipos de comida disponibles."""
    desayuno = "desayuno"
    almuerzo = "almuerzo"
    merienda = "merienda"
    cena = "cena"


class Condicion(enum.Enum):
    """Enum para representar las condiciones de un pedido."""
    regular = "Regular"
    excepcion = "Excepción"