from datetime import datetime
from enum import Enum
from sqlmodel import SQLModel, Field


class Source(str, Enum):
    reddit = 'reddit'
    youtube = 'youtube'


class ItemBase(SQLModel):
    source: Source
    external_id: str
    title: str
    text: str
    author: str | None = None
    url: str
    published_at: datetime | None = None
    classification: str | None = None
    score: float | None = None
    harmful: bool | None = None
    alert_sent: bool = False
    assessed_at: datetime | None = None


class Item(ItemBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ItemCreate(ItemBase):
    pass


class Assessment(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    item_id: int
    label: str
    probability: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
