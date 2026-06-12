"""Instancias de extensiones Flask compartidas en toda la aplicación."""

from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema

db = SQLAlchemy()
