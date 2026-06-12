"""Repositorio base genérico con operaciones CRUD comunes."""

import logging
from typing import Generic, TypeVar

from app.extensions import db

T = TypeVar("T", bound=db.Model)
logger = logging.getLogger(__name__)


class BaseRepository(Generic[T]):
    """Implementa operaciones CRUD genéricas sobre cualquier modelo SQLAlchemy.

    Esta clase actúa como puerta de entrada exclusiva a la base de datos;
    ninguna capa superior debe interactuar directamente con `db.session`.

    Args:
        model: Clase del modelo SQLAlchemy que administra este repositorio.
    """

    def __init__(self, model: type[T]) -> None:
        self.model = model

    # ── Lectura ───────────────────────────────────────────────────────────────

    def get_all(self) -> list[T]:
        """Retorna todos los registros del modelo."""
        return self.model.query.all()

    def get_by_id(self, record_id: int) -> T | None:
        """Retorna un registro por su clave primaria o None si no existe."""
        return db.session.get(self.model, record_id)

    def count(self) -> int:
        """Retorna el total de registros del modelo."""
        return self.model.query.count()

    # ── Escritura ─────────────────────────────────────────────────────────────

    def save(self, entity: T) -> T:
        """Persiste una entidad nueva o actualiza una existente.

        Args:
            entity: Instancia del modelo a guardar.

        Returns:
            La entidad guardada con los campos actualizados (ej. id generado).
        """
        db.session.add(entity)
        db.session.commit()
        db.session.refresh(entity)
        return entity

    def save_all(self, entities: list[T]) -> int:
        """Persiste una lista de entidades en un solo commit.

        Returns:
            Número de entidades guardadas.
        """
        for entity in entities:
            db.session.add(entity)
        db.session.commit()
        return len(entities)

    def delete(self, entity: T) -> None:
        """Elimina una entidad de la base de datos."""
        db.session.delete(entity)
        db.session.commit()

    # ── Control de sesión ────────────────────────────────────────────────────

    def rollback(self) -> None:
        """Revierte la transacción activa en caso de error."""
        db.session.rollback()
