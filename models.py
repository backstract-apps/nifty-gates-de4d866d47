from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text as text_sql, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class DutyEntries(Base):
    __tablename__ = "duty_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    duty_date_dt = Column(DateTime, server_default=text_sql("now()"))
    ghat_id = Column(Integer, nullable=True)
    mother_vessel_id = Column(Integer, nullable=True)
    lighter_vessel_id = Column(Integer, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    updated_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class DutyEntryEscorts(Base):
    __tablename__ = "duty_entry_escorts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    duty_entry_id = Column(Integer, nullable=True)
    escort_name = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class DutyEntryWorkers(Base):
    __tablename__ = "duty_entry_workers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    duty_entry_id = Column(Integer, nullable=True)
    worker_id = Column(Integer, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Ghats(Base):
    __tablename__ = "ghats"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ghat_name = Column(String)
    zone_code = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String)
    password = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Vessels(Base):
    __tablename__ = "vessels"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vessel_name = Column(String)
    vessel_type = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Workers(Base):
    __tablename__ = "workers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    worker_name = Column(String)
    worker_code = Column(String, nullable=True)
    worker_type = Column(String)
    phone = Column(String, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


