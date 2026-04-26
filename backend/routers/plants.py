"""CRUD for plants + group assignment."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from database import get_session
from models import (
    Event,
    EventRead,
    Group,
    GroupAssign,
    Plant,
    PlantCreate,
    PlantRead,
    PlantReadFull,
    PlantUpdate,
)

router = APIRouter()


def _plant_to_read(p: Plant) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "display_name": p.display_name,
        "care_info": p.care_info or {},
        "is_alive": p.is_alive,
        "created_at": p.created_at.isoformat(),
        "group_ids": p.group_ids or [],
    }


# ── LIST ──────────────────────────────────────────────────────

@router.get("/plants")
async def list_plants(
    group_id: int | None = None,
    search: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Plant).order_by(Plant.name))
    plants = result.scalars().all()

    out = []
    for p in plants:
        if group_id is not None:
            gids = p.group_ids or []
            if group_id not in gids:
                continue
        if search:
            haystack = (p.display_name or p.name).lower()
            if search.lower() not in haystack:
                continue
        out.append(_plant_to_read(p))
    return out


# ── GET ONE (with events) ────────────────────────────────────

@router.get("/plants/{plant_id}")
async def get_plant(
    plant_id: int,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    # Events are eager-loaded via selectin
    events = sorted(plant.events, key=lambda e: e.date, reverse=True)

    data = _plant_to_read(plant)
    data["events"] = [
        {
            "id": e.id,
            "plant_id": e.plant_id,
            "type": e.type,
            "date": e.date.isoformat(),
            "note": e.note,
        }
        for e in events
    ]
    return data


# ── UPDATE ────────────────────────────────────────────────────

@router.put("/plants/{plant_id}")
async def update_plant(
    plant_id: int,
    body: PlantUpdate,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    if body.display_name is not None:
        plant.display_name = body.display_name
    if body.is_alive is not None:
        plant.is_alive = body.is_alive

    session.add(plant)
    await session.commit()
    await session.refresh(plant)
    return _plant_to_read(plant)


# ── DELETE ────────────────────────────────────────────────────

@router.delete("/plants/{plant_id}")
async def delete_plant(
    plant_id: int,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    await session.delete(plant)
    await session.commit()
    return {"ok": True}


# ── ASSIGN GROUP ──────────────────────────────────────────────

@router.post("/plants/{plant_id}/groups")
async def assign_group(
    plant_id: int,
    body: GroupAssign,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    group = await session.get(Group, body.group_id)
    if not group:
        raise HTTPException(404, "Group not found")

    gids = list(plant.group_ids or [])
    if body.group_id not in gids:
        gids.append(body.group_id)
        plant.group_ids = gids
        session.add(plant)
        await session.commit()
        await session.refresh(plant)

    return _plant_to_read(plant)


# ── REMOVE FROM GROUP ─────────────────────────────────────────

@router.delete("/plants/{plant_id}/groups/{group_id}")
async def remove_from_group(
    plant_id: int,
    group_id: int,
    session: AsyncSession = Depends(get_session),
):
    plant = await session.get(Plant, plant_id)
    if not plant:
        raise HTTPException(404, "Plant not found")

    gids = list(plant.group_ids or [])
    if group_id in gids:
        gids.remove(group_id)
        plant.group_ids = gids
        session.add(plant)
        await session.commit()
        await session.refresh(plant)

    return _plant_to_read(plant)

