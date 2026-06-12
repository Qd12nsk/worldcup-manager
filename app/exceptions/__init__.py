"""Excepciones personalizadas de la aplicación."""


class AppException(Exception):
    """Excepción base de la aplicación. Todas las excepciones heredan de aquí."""

    def __init__(self, message: str = "Error interno", status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundException(AppException):
    """El recurso solicitado no existe en la base de datos."""

    def __init__(self, message: str = "Recurso no encontrado"):
        super().__init__(message, 404)


class ValidationException(AppException):
    """Los datos de entrada no cumplen las reglas de negocio."""

    def __init__(self, message: str = "Error de validación", errors: dict | None = None):
        super().__init__(message, 400)
        self.errors = errors or {}


class DuplicateException(AppException):
    """El recurso ya existe (violación de unicidad)."""

    def __init__(self, message: str = "El recurso ya existe"):
        super().__init__(message, 409)


class ExternalAPIException(AppException):
    """Error al comunicarse con la API externa de fútbol."""

    def __init__(self, message: str = "Error en la API externa"):
        super().__init__(message, 502)
