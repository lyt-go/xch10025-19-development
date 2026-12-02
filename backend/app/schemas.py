"""通用接口契约；模块字段由领域服务持有，不再为每个模块复制一份模型类。"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageResult(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = 1
    size: int = 20


class ActionResult(BaseModel):
    ok: bool
    message: str
    entry: dict[str, Any] | None = None


class EntryPayload(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)
    remark: str | None = None


class ActionPayload(BaseModel):
    action: str
    remark: str | None = None


class ClaimPayload(BaseModel):
    """取得样区接领凭据：按新编号或原样区旧名+分片预约。"""
    group: str
    section_no: str | None = None
    area: str | None = None
    section: str | None = None
    source: str | None = None


class EnterPayload(BaseModel):
    """栖息地工作台签进场；receipt_ok=False 模拟回执传输失败。"""
    section_no: str
    group: str
    receipt_ok: bool = True


class ObservePayload(BaseModel):
    """按现场进场单开始观察。"""
    section_no: str
    group: str
