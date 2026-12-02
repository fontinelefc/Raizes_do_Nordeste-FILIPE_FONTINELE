from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def enum_mysql(tipo):
    """Mapeia uma enumeração Python para a coluna ENUM do MySQL pelo valor."""
    return SAEnum(tipo, values_callable=lambda e: [item.value for item in e], native_enum=True)
