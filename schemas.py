from sqlmodel import SQLModel
from typing import Optional, List
from datetime import time


# ==========================================================
# 🚌 ROUTES
# ==========================================================
class RouteCreate(SQLModel):
    route_number: str
    start_stop: str
    end_stop: str
    description: Optional[str] = None


class RouteRead(SQLModel):
    id: int
    route_number: str
    start_stop: str
    end_stop: str
    description: Optional[str] = None


# ==========================================================
# 🚏 STOPS
# ==========================================================
class StopCreate(SQLModel):
    route_id: int
    name: str
    latitude: float
    longitude: float
    order: int


class StopRead(SQLModel):
    id: int
    route_id: int
    name: str
    latitude: float
    longitude: float
    order: int


# ==========================================================
# 🚍 BUSES
# ==========================================================
class BusCreate(SQLModel):
    bus_number: str
    route_id: Optional[int]
    latitude: float
    longitude: float
    speed: Optional[float] = None
    last_update: Optional[str] = None


class BusRead(SQLModel):
    id: int
    bus_number: str
    route_id: Optional[int]
    latitude: float
    longitude: float
    speed: Optional[float] = None
    last_update: Optional[str] = None


# ==========================================================
# 🕒 SCHEDULE
# ==========================================================
class ScheduleCreate(SQLModel):
    route_id: int
    stop_id: int
    start_time: time
    end_time: time
    interval_minutes: int
    day_type: Optional[str] = "weekday"
    bus_count: Optional[int] = None
    active: bool = True


class ScheduleRead(SQLModel):
    id: int
    route_id: int
    stop_id: int
    start_time: time
    end_time: time
    interval_minutes: int
    day_type: Optional[str] = "weekday"
    bus_count: Optional[int] = None
    active: bool = True


# Bulk schedule creation (օրինակ՝ Excel-ից JSON)
class ScheduleBulkCreate(SQLModel):
    items: List[ScheduleCreate]
