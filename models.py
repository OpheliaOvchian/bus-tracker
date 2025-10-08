from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import time



class BusRoute(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    route_number: str
    start_stop: str
    end_stop: str
    description: Optional[str] = None

    stops: List["BusStop"] = Relationship(back_populates="route")
    buses: List["Bus"] = Relationship(back_populates="route")


class BusStop(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    route_id: int = Field(foreign_key="busroute.id")
    name: str
    latitude: float
    longitude: float
    order: int

    route: Optional[BusRoute] = Relationship(back_populates="stops")


class Bus(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    bus_number: str
    route_id: int = Field(foreign_key="busroute.id")
    latitude: float
    longitude: float
    speed: Optional[float] = None
    last_update: Optional[str] = None

    route: Optional[BusRoute] = Relationship(back_populates="buses")

class Schedule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    route_id: int = Field(foreign_key="busroute.id")
    stop_id: int = Field(foreign_key="busstop.id")
    start_time: time
    end_time: time
    interval_minutes: int
    day_type: Optional[str] = "weekday"      # "weekday", "weekend", or "holiday"
    bus_count: Optional[int] = None          # number of active buses on this route
    active: bool = True                      # whether this schedule is active
