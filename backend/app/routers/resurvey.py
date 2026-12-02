"""历史样区复查定位接口：从旧普查结果定位栖息地复查记录，办理接领、进场与观察。

- 定位：旧普查记录 / 原样区旧名 / 分片新编号三个入口，都能查到分片真实位置及可办理的复查；
- 接领：取得样区接领凭据（预约），多组可各持凭据，实际接领人唯一；
- 进场：栖息地工作台签进场，回执传回普查可能成功或传输失败；
- 实际进场单位：两种情形下都以栖息地的复查记录为准。
"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.schemas import ClaimPayload, EnterPayload, ObservePayload
from app.services import resurvey

router = APIRouter(prefix="/api/resurvey", tags=["历史样区复查定位"])


@router.get("/locate")
def locate_resurvey(
    census_id: int | None = Query(default=None, description="旧普查记录ID"),
    keyword: str | None = Query(default=None, description="原样区旧名"),
    section_no: str | None = Query(default=None, description="分片新编号"),
) -> dict:
    """历史样区复查定位：找到原样区、筛选真实现场、列出可办理的复查。"""
    return resurvey.locate(census_id=census_id, keyword=keyword, section_no=section_no)


@router.post("/claim")
def claim_section(payload: ClaimPayload) -> dict:
    """取得样区接领凭据（预约）；冲突时给出仍可接手的范围。"""
    cred, message = resurvey.claim(
        payload.group,
        section_no=payload.section_no,
        area=payload.area,
        section=payload.section,
        source=payload.source,
    )
    return {"ok": cred is not None, "message": message, "凭据": cred}


@router.post("/enter")
def enter_section(payload: EnterPayload) -> dict:
    """栖息地工作台签进场；receipt_ok=False 模拟现场终端回执传输失败。"""
    cred, message = resurvey.enter(payload.section_no, payload.group, payload.receipt_ok)
    return {"ok": cred is not None, "message": message, "凭据": cred}


@router.post("/observe")
def observe_section(payload: ObservePayload) -> dict:
    """按现场进场单开始观察；只有预约时观察也随凭据保留。"""
    cred, message = resurvey.observe(payload.section_no, payload.group)
    return {"ok": cred is not None, "message": message, "凭据": cred}


@router.get("/holder")
def section_holder(section_no: str = Query(description="分片新编号或分片区域名")) -> dict:
    """从栖息地的复查记录查得实际进场单位。"""
    return resurvey.holder(section_no)
