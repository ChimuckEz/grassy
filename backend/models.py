from datetime import date, datetime
from enum import Enum
from typing import Optional

from sqlalchemy import JSON, Column, String
from sqlmodel import Field, Relationship, SQLModel


# ──────────────────────────── Enums ────────────────────────────


class EventType(str, Enum):
    PLANTED = "planted"
    WATERED = "watered"
    REPOTTED = "repotted"
    SPROUTED = "sprouted"
    BLOOMED = "bloomed"
    DIED = "died"
    NOTE = "note"


# ──────────────────────────── Tables ───────────────────────────


class Group(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    color: str = "#4f98a3"
    description: str | None = None


class Plant(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    display_name: str | None = None
    care_info: dict | None = Field(default=None, sa_column=Column(JSON))
    is_alive: bool = True
    created_at: datetime = Field(
        default_factory=datetime.utcnow
    )
    group_ids: list | None = Field(default=None, sa_column=Column(JSON))

    events: list["Event"] = Relationship(
        back_populates="plant",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "lazy": "selectin"},
    )


class Event(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    plant_id: int = Field(foreign_key="plant.id", index=True)
    type: str = Field(sa_column=Column(String, nullable=False))
    date: date
    note: str | None = None

    plant: Optional["Plant"] = Relationship(back_populates="events")


# ──────────────────────── API Schemas ──────────────────────────


class PlantCreate(SQLModel):
    name: str
    display_name: str | None = None
    care_info: dict = {}


class PlantUpdate(SQLModel):
    display_name: str | None = None
    is_alive: bool | None = None


class PlantRead(SQLModel):
    id: int
    name: str
    display_name: str | None = None
    care_info: dict = {}
    is_alive: bool = True
    created_at: datetime
    group_ids: list[int] = []


class EventRead(SQLModel):
    id: int
    plant_id: int
    type: str
    date: date
    note: str | None = None


class PlantReadFull(PlantRead):
    events: list[EventRead] = []


class GroupCreate(SQLModel):
    name: str
    color: str = "#4f98a3"
    description: str | None = None


class GroupUpdate(SQLModel):
    name: str | None = None
    color: str | None = None
    description: str | None = None


class GroupRead(SQLModel):
    id: int
    name: str
    color: str
    description: str | None = None


class EventCreate(SQLModel):
    plant_id: int
    type: EventType
    date: date
    note: str | None = None


class EventUpdate(SQLModel):
    type: Optional[EventType] = None
    date: Optional[date] = None
    note: Optional[str] = None


class GroupAssign(SQLModel):
    group_id: int

