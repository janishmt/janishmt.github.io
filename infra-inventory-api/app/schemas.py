from datetime import datetime
from enum import StrEnum
from ipaddress import ip_address

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AssetType(StrEnum):
    server = "server"
    switch = "switch"
    router = "router"
    firewall = "firewall"
    vm = "vm"


class Environment(StrEnum):
    prod = "prod"
    preprod = "preprod"
    dev = "dev"


class Status(StrEnum):
    active = "active"
    maintenance = "maintenance"
    decommissioned = "decommissioned"


class AssetBase(BaseModel):
    hostname: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9.-]*$")
    ip_address: str
    type: AssetType
    os: str | None = None
    environment: Environment
    status: Status = Status.active
    owner: str | None = None

    @field_validator("ip_address")
    @classmethod
    def valid_ip(cls, v: str) -> str:
        return str(ip_address(v))  # lève ValueError si l'adresse est invalide


class AssetCreate(AssetBase):
    pass


class AssetUpdate(BaseModel):
    os: str | None = None
    environment: Environment | None = None
    status: Status | None = None
    owner: str | None = None


class AssetOut(AssetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class Stats(BaseModel):
    total: int
    by_type: dict[str, int]
    by_environment: dict[str, int]
    by_status: dict[str, int]
