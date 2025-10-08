from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select
from dotenv import load_dotenv
import os, requests

# Տեղական ֆայլերից ներմուծումներ
from db import create_db_and_tables, get_session
from models import Bus, BusRoute, BusStop, Schedule
from schemas import (
    BusCreate, BusRead,
    RouteCreate, RouteRead,
    StopCreate, StopRead,
    ScheduleCreate, ScheduleRead, ScheduleBulkCreate
)

# ----------------------------------------------------
# Load environment variables
# ----------------------------------------------------
load_dotenv()

TRACCAR_SERVER = os.getenv("TRACCAR_SERVER", "http://13.61.135.8:8082/api")
TRACCAR_TOKEN = os.getenv("TRACCAR_TOKEN")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")

headers = {"Authorization": f"Bearer {TRACCAR_TOKEN}"}

# ----------------------------------------------------
# FastAPI setup
# ----------------------------------------------------
app = FastAPI(title="Bus Tracking System")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (HTML, CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ----------------------------------------------------
# Startup: Create DB tables
# ----------------------------------------------------
@app.on_event("startup")
def on_startup():
    create_db_and_tables()

# ----------------------------------------------------
# Root redirect to static/index.html
# ----------------------------------------------------
@app.get("/")
def redirect_to_map():
    return RedirectResponse(url="/static/index.html")

# ----------------------------------------------------
# CONFIG endpoint (frontend gets Yandex API key)
# ----------------------------------------------------
@app.get("/config")
def get_config():
    return {"YANDEX_API_KEY": YANDEX_API_KEY}

# ----------------------------------------------------
# VEHICLES: Fetch GPS data from Traccar
# ----------------------------------------------------
@app.get("/vehicles")
def get_vehicles(session: Session = Depends(get_session)):
    try:
        res = requests.get(f"{TRACCAR_SERVER}/positions", headers=headers)
        res.raise_for_status()
        data = res.json()

        vehicles = []
        for pos in data:
            bus = Bus(
                bus_number=str(pos.get("deviceId")),
                route_id=1,
                latitude=pos.get("latitude"),
                longitude=pos.get("longitude"),
                speed=0.0,
                last_update=pos.get("fixTime"),
            )
            session.add(bus)
            vehicles.append({
                "id": pos.get("deviceId"),
                "latitude": pos.get("latitude"),
                "longitude": pos.get("longitude"),
                "timestamp": pos.get("fixTime")
            })

        session.commit()
        return vehicles

    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Traccar connection error: {e}")

# ----------------------------------------------------
# ROUTE: Use Yandex Directions API
# ----------------------------------------------------
@app.get("/route")
def get_route(start_lat: float, start_lon: float, end_lat: float, end_lon: float):
    try:
        url = (
            f"https://api.routing.yandex.net/v2/route?"
            f"apikey={YANDEX_API_KEY}&waypoints={start_lon},{start_lat}|{end_lon},{end_lat}"
        )
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Yandex API error: {e}")

# ----------------------------------------------------
# ROUTES CRUD
# ----------------------------------------------------
@app.post("/routes", response_model=RouteRead)
def create_route(route: RouteCreate, session: Session = Depends(get_session)):
    obj = BusRoute(**route.dict())
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj

@app.get("/routes", response_model=list[RouteRead])
def list_routes(session: Session = Depends(get_session)):
    return session.exec(select(BusRoute)).all()

@app.get("/routes/{route_id}/stops", response_model=list[StopRead])
def route_stops(route_id: int, session: Session = Depends(get_session)):
    stops = session.exec(
        select(BusStop).where(BusStop.route_id == route_id).order_by(BusStop.order)
    ).all()
    return stops

# ----------------------------------------------------
# STOPS CRUD
# ----------------------------------------------------
@app.post("/stops", response_model=StopRead)
def create_stop(stop: StopCreate, session: Session = Depends(get_session)):
    if not session.get(BusRoute, stop.route_id):
        raise HTTPException(400, "Route does not exist")
    obj = BusStop(**stop.dict())
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj

@app.get("/stops", response_model=list[StopRead])
def list_stops(session: Session = Depends(get_session)):
    return session.exec(select(BusStop).order_by(BusStop.route_id, BusStop.order)).all()

# ----------------------------------------------------
# SCHEDULE CRUD
# ----------------------------------------------------
@app.post("/schedule", response_model=ScheduleRead)
def create_schedule(item: ScheduleCreate, session: Session = Depends(get_session)):
    if not session.get(BusRoute, item.route_id):
        raise HTTPException(400, "Route does not exist")
    if not session.get(BusStop, item.stop_id):
        raise HTTPException(400, "Stop does not exist")
    obj = Schedule(**item.dict())
    session.add(obj)
    session.commit()
    session.refresh(obj)
    return obj

@app.post("/schedule/bulk")
def bulk_schedule(payload: ScheduleBulkCreate, session: Session = Depends(get_session)):
    for item in payload.items:
        if not session.get(BusRoute, item.route_id) or not session.get(BusStop, item.stop_id):
            raise HTTPException(400, f"FK missing for route_id={item.route_id} stop_id={item.stop_id}")
        session.add(Schedule(**item.dict()))
    session.commit()
    return {"status": "ok", "inserted": len(payload.items)}

@app.get("/routes/{route_id}/timetable")
def timetable(route_id: int, session: Session = Depends(get_session)):
    stops = session.exec(
        select(BusStop).where(BusStop.route_id == route_id).order_by(BusStop.order)
    ).all()
    result = []
    for s in stops:
        schedules = session.exec(
            select(Schedule).where(Schedule.route_id == route_id, Schedule.stop_id == s.id)
        ).all()
        result.append({
            "stop_id": s.id,
            "stop_name": s.name,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "schedule": [
                {
                    "start_time": str(t.start_time),
                    "end_time": str(t.end_time),
                    "interval_minutes": t.interval_minutes
                } for t in schedules
            ]
        })
    return {"route_id": route_id, "stops": result}


# ----------------------------------------------------
# Health check
# ----------------------------------------------------
@app.get("/healthcheck")
def healthcheck():
    return {"status": "ok", "service": "Bus Tracking System"}


# ----------------------------------------------------
# DELETE ROUTE by id
# ----------------------------------------------------
@app.delete("/routes/{route_id}")
def delete_route(route_id: int, session: Session = Depends(get_session)):
    route = session.get(BusRoute, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    session.delete(route)
    session.commit()
    return {"status": "deleted", "route_id": route_id}


# ----------------------------------------------------
# DELETE STOP by id
# ----------------------------------------------------
@app.delete("/stops/{stop_id}")
def delete_stop(stop_id: int, session: Session = Depends(get_session)):
    stop = session.get(BusStop, stop_id)
    if not stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    session.delete(stop)
    session.commit()
    return {"status": "deleted", "stop_id": stop_id}


# ----------------------------------------------------
# DELETE SCHEDULE by id
# ----------------------------------------------------
@app.delete("/schedule/{schedule_id}")
def delete_schedule(schedule_id: int, session: Session = Depends(get_session)):
    sched = session.get(Schedule, schedule_id)
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")
    session.delete(sched)
    session.commit()
    return {"status": "deleted", "schedule_id": schedule_id}


@app.put("/routes/{route_id}", response_model=RouteRead)
def update_route(route_id: int, route_data: RouteCreate, session: Session = Depends(get_session)):
    route = session.get(BusRoute, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")

    for key, value in route_data.dict(exclude_unset=True).items():
        setattr(route, key, value)

    session.add(route)
    session.commit()
    session.refresh(route)
    return route

@app.put("/stops/{stop_id}", response_model=StopRead)
def update_stop(stop_id: int, stop_data: StopCreate, session: Session = Depends(get_session)):
    stop = session.get(BusStop, stop_id)
    if not stop:
        raise HTTPException(status_code=404, detail="Stop not found")

    for key, value in stop_data.dict(exclude_unset=True).items():
        setattr(stop, key, value)

    session.add(stop)
    session.commit()
    session.refresh(stop)
    return stop


@app.put("/schedule/{schedule_id}", response_model=ScheduleRead)
def update_schedule(schedule_id: int, sched_data: ScheduleCreate, session: Session = Depends(get_session)):
    sched = session.get(Schedule, schedule_id)
    if not sched:
        raise HTTPException(status_code=404, detail="Schedule not found")

    for key, value in sched_data.dict(exclude_unset=True).items():
        setattr(sched, key, value)

    session.add(sched)
    session.commit()
    session.refresh(sched)
    return sched

@app.get("/routes/{route_id}/path")
def get_route_path(route_id: int, session: Session = Depends(get_session)):
    stops = session.exec(
        select(BusStop)
        .where(BusStop.route_id == route_id)
        .order_by(BusStop.order)
    ).all()
    if not stops:
        raise HTTPException(status_code=404, detail="No stops found for this route")

    return [
        {"lat": s.latitude, "lon": s.longitude, "name": s.name}
        for s in stops
    ]