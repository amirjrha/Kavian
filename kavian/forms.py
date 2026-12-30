import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .db import PERMS


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Name = Annotated[str, Field(min_length=1, max_length=96, pattern=r"^[\p{L}\p{N}_.@+ -]+$")]
LoginName = Annotated[str, Field(pattern=r"^[A-Za-z0-9_][A-Za-z0-9_.@+-]{0,95}$")]
Amount = Annotated[int, Field(ge=0, le=9007199254740991, strict=True)]
Id = Annotated[int, Field(ge=1, le=2147483647)]
Ids = Annotated[list[Id], Field(max_length=500)]
Code = Annotated[str, Field(pattern=r"^(?:[0-9]{6})?$")]


class Login(Model):
    name: LoginName
    password: str = Field(max_length=256)
    code: Code = ""


class Change(Model):
    password: str = Field(max_length=256)
    new: str = Field(default="", max_length=256)
    code: Code = ""


class Member(Model):
    name: LoginName
    quota: Amount = 0
    expires: Amount = 0
    state: Literal["active", "disabled", "on_hold", "expired", "limited"] = "active"
    groups: Ids = []
    owner_id: Id | None = None
    note: str = Field(default="", max_length=1024)
    links: list[str] = Field(default=[], max_length=64)

    @field_validator("links")
    @classmethod
    def links_ok(cls, v):
        if any(
            not re.fullmatch(r"(?:vless|vmess|ss|trojan|hysteria2|tuic|wg)://[!-~]{3,4096}", x) for x in v
        ):
            raise ValueError("invalid link")
        return v


class Bulk(Model):
    ids: Ids
    action: Literal["active", "disabled", "reset", "extend", "quota", "groups", "delete", "rotate"]
    value: Amount = 0
    groups: Ids = []
    confirm: bool = False


class AdminInput(Model):
    name: LoginName
    role_id: Id
    enabled: bool = True
    password: str = Field("", max_length=256)


class RoleInput(Model):
    name: Name
    grants: list[str] = Field(max_length=32)

    @field_validator("grants")
    @classmethod
    def perm(cls, v):
        if not set(v) <= set(PERMS):
            raise ValueError("invalid grants")
        return sorted(set(v))


class KeyInput(Model):
    name: Name
    scopes: list[
        Literal[
            "overview", "users", "users.write", "nodes", "hosts", "groups", "cores", "templates", "reports"
        ]
    ] = Field(min_length=1, max_length=10)
    days: int = Field(ge=1, le=365)


class Preferences(Model):
    title: Name = "Kavian"
    prefix: str = Field(pattern=r"^[A-Za-z0-9_-]{1,60}$", default="sub")
    base: str = Field(default="", max_length=280)
    alerts: bool = True
    ttl: int = Field(default=12, ge=1, le=72)

    @field_validator("prefix")
    @classmethod
    def prefix_safe(cls, v):
        if v.lower() in ["api", "assets", "dashboard", "health", "ready", "docs", "agent", "openapi"]:
            raise ValueError("path")
        return v

    @field_validator("base")
    @classmethod
    def base_safe(cls, v):
        if not v:
            return ""
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]{1,5})?/?", v):
            raise ValueError("https")
        urlsplit(v).port
        return v.rstrip("/")


class Node(Model):
    address: str = Field(min_length=1, max_length=253)
    core: Id | None = None
    groups: Ids = []
    enabled: bool = True


class Host(Model):
    address: str = Field(pattern=r"^[a-zA-Z0-9._:-]{1,253}$")
    port: int = Field(default=443, ge=1, le=65535)
    tag: str = Field(default="", max_length=120)
    groups: Ids = []
    enabled: bool = True
    # Template interpolation is a two-token string replacement, never executable code.
    link: str = Field(default="", max_length=4096)

    @field_validator("link")
    @classmethod
    def check_link(cls, v):
        if v:
            if "{uid}" not in v:
                raise ValueError("missing uid")
            Member.links_ok([v])
        return v


class Group(Model):
    tags: list[str] = Field(default=[], max_length=500)
    description: str = Field(default="", max_length=500)


class Core(Model):
    format: Literal["xray", "sing-box", "json"] = "xray"
    config: dict


class Template(Model):
    quota: Amount = 0
    days: int = Field(ge=0, le=36500, default=30)
    groups: Ids = []


class Resource(Model):
    name: Name
    data: dict


FORM = {"nodes": Node, "hosts": Host, "groups": Group, "cores": Core, "templates": Template}


class Count(Model):
    id: Id
    up: Amount
    down: Amount


class Heartbeat(Model):
    seq: Amount
    cpu: float = Field(ge=0, le=100)
    ram: float = Field(ge=0, le=100)
    disk: float = Field(ge=0, le=100)
    usage: list[Count] = Field(default=[], max_length=4000)
