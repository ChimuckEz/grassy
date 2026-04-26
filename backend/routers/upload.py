"""CSV upload & parsing — supports both greens and succulents formats."""

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from database import get_session
from models import Group, Plant

router = APIRouter()

# Normalized column names that map to the plant name
_NAME_COLS = {"культура", "вид", "culture", "species", "name"}
# Normalized column names that map to the plant group
_GROUP_COLS = {"группа", "group"}


@router.post("/upload")
async def upload_csv(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    raw = await file.read()
    text = raw.decode("utf-8-sig")  # handle BOM

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="Empty or invalid CSV file")

    # Build mapping: normalized header → original header
    norm_to_orig: dict[str, str] = {}
    for orig in reader.fieldnames:
        norm_to_orig[orig.strip().lower()] = orig

    norm_headers = set(norm_to_orig.keys())

    # --- detect name column ---
    name_col_orig: str | None = None
    for candidate in _NAME_COLS:
        if candidate in norm_headers:
            name_col_orig = norm_to_orig[candidate]
            break
    if not name_col_orig:
        raise HTTPException(
            status_code=400,
            detail="Cannot find name column (культура / вид / name / species)",
        )

    # --- detect group column ---
    group_col_orig: str | None = None
    for candidate in _GROUP_COLS:
        if candidate in norm_headers:
            group_col_orig = norm_to_orig[candidate]
            break

    # Columns to skip when building care_info
    skip_norms = _NAME_COLS | _GROUP_COLS

    plants_created: list[Plant] = []
    group_cache: dict[str, Group] = {}

    for row in reader:
        # skip empty rows
        if not any((v or "").strip() for v in row.values()):
            continue

        plant_name = (row.get(name_col_orig) or "").strip()
        if not plant_name:
            continue

        # Build care_info from remaining columns
        care_info: dict[str, str] = {}
        for orig_key in reader.fieldnames:
            norm_key = orig_key.strip().lower()
            if norm_key in skip_norms:
                continue
            val = (row.get(orig_key) or "").strip()
            if val:
                care_info[orig_key.strip()] = val

        # Handle group
        group_ids: list[int] = []
        if group_col_orig:
            gname = (row.get(group_col_orig) or "").strip()
            if gname:
                if gname not in group_cache:
                    result = await session.execute(
                        select(Group).where(Group.name == gname)
                    )
                    existing = result.first()
                    if not existing:
                        existing = Group(name=gname)
                        session.add(existing)
                        await session.flush()
                    group_cache[gname] = existing
                group_ids.append(group_cache[gname].id)  # type: ignore[arg-type]

        plant = Plant(
            name=plant_name,
            care_info=care_info,
            group_ids=group_ids,
        )
        session.add(plant)
        plants_created.append(plant)

    await session.commit()

    # Refresh to get auto-generated IDs
    for p in plants_created:
        await session.refresh(p)

    return {
        "imported": len(plants_created),
        "plants": [
            {
                "id": p.id,
                "name": p.name,
                "care_info": p.care_info or {},
                "group_ids": p.group_ids or [],
                "is_alive": p.is_alive,
                "created_at": p.created_at.isoformat(),
            }
            for p in plants_created
        ],
    }

