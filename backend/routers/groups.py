"""CRUD for groups."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from database import get_session
from models import Group, GroupCreate, GroupRead, GroupUpdate, Plant

router = APIRouter()


@router.get("/groups")
async def list_groups(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Group).order_by(Group.name))
    groups = result.scalars().all()

    return [
        {"id": g.id, "name": g.name, "color": g.color, "description": g.description}
        for g in groups
    ]


@router.post("/groups", status_code=201)
async def create_group(
    body: GroupCreate,
    session: AsyncSession = Depends(get_session),
):
    group = Group(**body.model_dump())
    session.add(group)
    await session.commit()
    await session.refresh(group)
    return {"id": group.id, "name": group.name, "color": group.color, "description": group.description}


@router.put("/groups/{group_id}")
async def update_group(
    group_id: int,
    body: GroupUpdate,
    session: AsyncSession = Depends(get_session),
):
    group = await session.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found")

    update_data = body.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(group, key, val)

    session.add(group)
    await session.commit()
    await session.refresh(group)
    return {"id": group.id, "name": group.name, "color": group.color, "description": group.description}


@router.delete("/groups/{group_id}")
async def delete_group(
    group_id: int,
    session: AsyncSession = Depends(get_session),
):
    group = await session.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found")

    # Remove this group from all plants that reference it
    result = await session.execute(select(Plant))
    for plant in result.all():
        gids = list(plant.group_ids or [])
        if group_id in gids:
            gids.remove(group_id)
            plant.group_ids = gids
            session.add(plant)

    await session.delete(group)
    await session.commit()
    return {"ok": True}

