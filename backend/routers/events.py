"""CRUD for events + chart data endpoint."""

from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from database import get_session
from models import Event, EventCreate, EventUpdate, Plant

router = APIRouter()


# ── LIST (with filters) ──────────────────────────────────────

@router.get("/events")
async def list_events(
    plant_id: int | None = None,
    group_id: int | None = None,
    date_from: date_type | None = Query(default=None, alias="from"),
    date_to: date_type | None = Query(default=None, alias="to"),
    session: AsyncSession = Depends(get_session),
):
    query = select(Event)

    if plant_id is not None:
        query = query.where(Event.plant_id == plant_id)

    if date_from is not None:
        query = query.where(Event.date >= date_from)
    if date_to is not None:
        query = query.where(Event.date <= date_to)

    query = query.order_by(Event.date.desc())
    result = await session.execute(query)
    events = result.all()

    # If group_id filter requested, narrow down to plants in that group
    if group_id is not None:
        plant_result = await session.execute(select(Plant))
        valid_plant_ids = set()
        for p in plant_result.all():
            if group_id in (p.group_ids or []):
                valid_plant_ids.add(p.id)
        events = [e for e in events if e.plant_id in valid_plant_ids]

    return [
        {
            "id": e.id,
            "plant_id": e.plant_id,
            "type": e.type,
            "date": e.date.isoformat(),
            "note": e.note,
        }
        for e in events
    ]


# ── CREATE ────────────────────────────────────────────────────

@router.post("/events", status_code=201)
async def create_event(
    body: EventCreate,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, body.plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    event = Event(
        plant_id=body.plant_id,
        type=body.type.value,
        date=body.date,
        note=body.note,
    )
    session.add(event)

    # If plant died, auto-update status
    if body.type.value == "died":
        plant.is_alive = False
        session.add(plant)

    await session.commit()
    await session.refresh(event)

    return {
        "id": event.id,
        "plant_id": event.plant_id,
        "type": event.type,
        "date": event.date.isoformat(),
        "note": event.note,
    }


# ── UPDATE ────────────────────────────────────────────────────

@router.put("/events/{event_id}")
async def update_event(
    event_id: int,
    body: EventUpdate,
    session: AsyncSession = Depends(get_session),
):
    event = await session.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")

    if body.type is not None:
        event.type = body.type.value
    if body.date is not None:
        event.date = body.date
    if body.note is not None:
        event.note = body.note

    session.add(event)
    await session.commit()
    await session.refresh(event)

    return {
        "id": event.id,
        "plant_id": event.plant_id,
        "type": event.type,
        "date": event.date.isoformat(),
        "note": event.note,
    }


# ── DELETE ────────────────────────────────────────────────────

@router.delete("/events/{event_id}")
async def delete_event(
    event_id: int,
    session: AsyncSession = Depends(get_session),
):
    event = await session.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")

    await session.delete(event)
    await session.commit()
    return {"ok": True}


# ── CHART DATA ────────────────────────────────────────────────

@router.get("/chart")
async def get_chart_data(
    plant_ids: list[int] = Query(default=[]),
    group_id: int | None = None,
    date_from: date_type | None = Query(default=None, alias="from"),
    date_to: date_type | None = Query(default=None, alias="to"),
    session: AsyncSession = Depends(get_session),
):
    target_ids: set[int] = set(plant_ids)

    # If group_id given, add all plants from that group
    if group_id is not None:
        result = await session.execute(select(Plant))
        for p in result.all():
            if group_id in (p.group_ids or []):
                target_ids.add(p.id)  # type: ignore[arg-type]

    # Build event query
    query = select(Event)
    if target_ids:
        query = query.where(Event.plant_id.in_(target_ids))
    if date_from:
        query = query.where(Event.date >= date_from)
    if date_to:
        query = query.where(Event.date <= date_to)
    query = query.order_by(Event.date)

    result = await session.execute(query)
    events = result.all()

    # Collect plant info
    all_plant_ids = {e.plant_id for e in events}
    plants_map: dict[int, Plant] = {}
    if all_plant_ids:
        pr = await session.execute(select(Plant).where(Plant.id.in_(all_plant_ids)))
        for p in pr.all():
            plants_map[p.id] = p

    # Group events by plant
    datasets: dict[int, dict] = {}
    labels: set[str] = set()

    for ev in events:
        pid = ev.plant_id
        if pid not in datasets:
            plant = plants_map.get(pid)
            datasets[pid] = {
                "plant_id": pid,
                "plant_name": (plant.display_name or plant.name) if plant else "?",
                "events": [],
            }
        ds = ev.date.isoformat()
        labels.add(ds)
        datasets[pid]["events"].append(
            {
                "date": ds,
                "type": ev.type,
                "note": ev.note,
            }
        )

    return {
        "labels": sorted(labels),
        "datasets": list(datasets.values()),
    }

