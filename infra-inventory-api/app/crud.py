from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas


def list_assets(db: Session, type=None, environment=None, status=None, q=None, skip=0, limit=100):
    stmt = select(models.Asset)
    if type:
        stmt = stmt.where(models.Asset.type == type.value)
    if environment:
        stmt = stmt.where(models.Asset.environment == environment.value)
    if status:
        stmt = stmt.where(models.Asset.status == status.value)
    if q:
        stmt = stmt.where(models.Asset.hostname.ilike(f"%{q}%"))
    return db.scalars(stmt.order_by(models.Asset.hostname).offset(skip).limit(limit)).all()


def get_asset(db: Session, asset_id: int):
    return db.get(models.Asset, asset_id)


def find_conflict(db: Session, hostname: str, ip: str):
    stmt = select(models.Asset).where((models.Asset.hostname == hostname) | (models.Asset.ip_address == ip))
    return db.scalars(stmt).first()


def create_asset(db: Session, data: schemas.AssetCreate):
    asset = models.Asset(**data.model_dump(mode="json"))
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def update_asset(db: Session, asset: models.Asset, data: schemas.AssetUpdate):
    for field, value in data.model_dump(mode="json", exclude_unset=True).items():
        setattr(asset, field, value)
    db.commit()
    db.refresh(asset)
    return asset


def delete_asset(db: Session, asset: models.Asset):
    db.delete(asset)
    db.commit()


def stats(db: Session) -> schemas.Stats:
    def count_by(col):
        rows = db.execute(select(col, func.count()).group_by(col)).all()
        return {k: v for k, v in rows}

    total = db.scalar(select(func.count()).select_from(models.Asset)) or 0
    return schemas.Stats(
        total=total,
        by_type=count_by(models.Asset.type),
        by_environment=count_by(models.Asset.environment),
        by_status=count_by(models.Asset.status),
    )
