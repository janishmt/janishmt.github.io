import csv
import io
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from . import crud, schemas
from .database import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Infra Inventory API",
    description="Référentiel technique des équipements du SI (serveurs, réseau, VM).",
    version="1.0.0",
    lifespan=lifespan,
)


def get_or_404(asset_id: int, db: Session):
    asset = crud.get_asset(db, asset_id)
    if not asset:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Équipement introuvable")
    return asset


@app.get("/health", tags=["monitoring"])
def health():
    return {"status": "ok"}


@app.get("/assets", response_model=list[schemas.AssetOut], tags=["assets"])
def list_assets(
    type: schemas.AssetType | None = None,
    environment: schemas.Environment | None = None,
    status_: schemas.Status | None = Query(None, alias="status"),
    q: str | None = Query(None, description="Recherche sur le hostname"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return crud.list_assets(db, type, environment, status_, q, skip, limit)


@app.post("/assets", response_model=schemas.AssetOut, status_code=201, tags=["assets"])
def create_asset(data: schemas.AssetCreate, db: Session = Depends(get_db)):
    if crud.find_conflict(db, data.hostname, data.ip_address):
        raise HTTPException(status.HTTP_409_CONFLICT, "Hostname ou adresse IP déjà utilisé")
    return crud.create_asset(db, data)


@app.get("/assets/export.csv", tags=["assets"])
def export_csv(db: Session = Depends(get_db)):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "hostname", "ip_address", "type", "os", "environment", "status", "owner"])
    for a in crud.list_assets(db, limit=10_000):
        writer.writerow([a.id, a.hostname, a.ip_address, a.type, a.os, a.environment, a.status, a.owner])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=inventory.csv"},
    )


@app.get("/assets/{asset_id}", response_model=schemas.AssetOut, tags=["assets"])
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    return get_or_404(asset_id, db)


@app.patch("/assets/{asset_id}", response_model=schemas.AssetOut, tags=["assets"])
def update_asset(asset_id: int, data: schemas.AssetUpdate, db: Session = Depends(get_db)):
    return crud.update_asset(db, get_or_404(asset_id, db), data)


@app.delete("/assets/{asset_id}", status_code=204, tags=["assets"])
def delete_asset(asset_id: int, db: Session = Depends(get_db)):
    crud.delete_asset(db, get_or_404(asset_id, db))


@app.get("/stats", response_model=schemas.Stats, tags=["monitoring"])
def stats(db: Session = Depends(get_db)):
    return crud.stats(db)
