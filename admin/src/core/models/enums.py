import enum


class EstadoPedido(enum.Enum):
    confirmado = "confirmado"
    autorizado = "autorizado"
    rechazado = "rechazado"


class TipoComida(enum.Enum):
    desayuno = "desayuno"
    almuerzo = "almuerzo"
    merienda = "merienda"
    cena = "cena"


class Condicion(enum.Enum):
    regular = "Regular"
    excepcion = "Excepción"