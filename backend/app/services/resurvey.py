"""历史样区复查定位领域服务（栖息地调查 ⇄ 种群普查）。

业务背景：老普查样区拆分后（如原样区 → 北片/南片），普查员需要从旧普查结果
定位栖息地复查记录，找到原样区、筛选真实现场并取得样区接领凭据。

数据归属：
- 复查记录挂在 habitat_survey 模块（分片行带有 原样区/分片编号/真实位置/凭据列表），
  实际进场单位一律以栖息地的复查记录为准；
- 历史普查数量仍归整块原样区，不复制到北、南各一份；
- 同一分片只能有一个实际接领人（现场已批准进场），其余组可持预约凭据，
  并从原申请看到仍可接手的范围。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from app.store import store

HABITAT = "habitat_survey"
CENSUS = "population_census"

# 凭据来源
SOURCE_OLD_NAME = "旧名预约"
SOURCE_NEW_NO = "新编号核对"
SOURCES = (SOURCE_OLD_NAME, SOURCE_NEW_NO)

# 凭据生命周期
ENTRY_BOOKED = "已预约"      # 普通预约：已取得接领凭据，现场尚未批准进场
ENTRY_APPROVED = "已进场"    # 栖息地工作台已签进场（实际接领人）
RECEIPT_PENDING = "未回传"
RECEIPT_OK = "回执已回传"
RECEIPT_FAILED = "回执传输失败"
WATCH_NONE = "未开始"
WATCH_DOING = "观察中"

# 复查记录处于这些状态时视为“可办理的复查”
WORKABLE_STATUS = ("待调查", "调查中", "需复查")


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _habitat_rows() -> list[dict[str, Any]]:
    return store.rows(HABITAT)


def section_rows() -> list[dict[str, Any]]:
    """所有拆分出来的复查分片（带分片编号的栖息地复查记录）。"""
    return [row for row in _habitat_rows() if str(row.get("分片编号", "")).strip()]


def find_section(region_or_no: str, remark: str = "") -> dict[str, Any] | None:
    """按调查区域名或分片编号定位复查分片；备注里带新编号时也能识别。"""
    key = str(region_or_no or "").strip()
    note = str(remark or "")
    for row in section_rows():
        if key and key in (str(row.get("调查区域", "")), str(row.get("分片编号", ""))):
            return row
    for row in section_rows():
        no = str(row.get("分片编号", ""))
        if no and no in note:
            return row
    return None


def _credentials(row: dict[str, Any]) -> list[dict[str, Any]]:
    return list(row.get("凭据列表") or [])


def _credential_of(row: dict[str, Any], group: str) -> dict[str, Any] | None:
    for cred in _credentials(row):
        if str(cred.get("接领组", "")) == group:
            return cred
    return None


def _approved_credential(row: dict[str, Any]) -> dict[str, Any] | None:
    """现场已批准进场的凭据（同一分片至多一个实际接领人）。"""
    for cred in _credentials(row):
        if cred.get("进场状态") == ENTRY_APPROVED:
            return cred
    return None


def available_sections(original_area: str) -> list[dict[str, Any]]:
    """仍可接手的范围：同一原样区下尚无实际接领人的分片。"""
    rest = []
    for row in section_rows():
        if str(row.get("原样区", "")) != original_area:
            continue
        if _approved_credential(row) is None:
            rest.append({
                "分片编号": row.get("分片编号"),
                "分片名称": row.get("分片名称"),
                "调查区域": row.get("调查区域"),
                "真实位置": row.get("真实位置"),
            })
    return rest


def _available_text(original_area: str) -> str:
    rest = available_sections(original_area)
    if not rest:
        return "同原样区暂无仍可接手的分片"
    names = "、".join(f"{item['分片名称']}（{item['分片编号']}）" for item in rest)
    return f"仍可接手范围：{names}"


def _section_view(row: dict[str, Any]) -> dict[str, Any]:
    approved = _approved_credential(row)
    creds = _credentials(row)
    original = str(row.get("原样区", ""))
    return {
        "复查记录id": row.get("id"),
        "调查区域": row.get("调查区域"),
        "分片名称": row.get("分片名称"),
        "分片编号": row.get("分片编号"),
        "真实位置": row.get("真实位置"),
        "复查状态": row.get("status"),
        "可办理复查": row.get("status") in WORKABLE_STATUS,
        "实际接领组": approved.get("接领组") if approved else None,
        "进场状态": approved.get("进场状态") if approved else "尚未批准进场",
        "回执状态": approved.get("回执状态") if approved else (
            creds[-1].get("回执状态") if creds else RECEIPT_PENDING
        ),
        "观察状态": approved.get("观察状态") if approved else (
            WATCH_DOING if any(c.get("观察状态") == WATCH_DOING for c in creds) else WATCH_NONE
        ),
        "预约组": [str(c.get("接领组", "")) for c in creds],
        "凭据列表": creds,
        "继承历史数量": 0,
        "数量归属": f"历史数量仍归整块原样区「{original}」所有，不复制到本分片",
    }


def _original_for_region(region: str) -> str | None:
    """由任意区域名（旧名或分片区域名）反查原样区。"""
    for row in section_rows():
        if str(row.get("原样区", "")) == region:
            return region
    for row in section_rows():
        if str(row.get("调查区域", "")) == region:
            return str(row.get("原样区", ""))
    return None


def _resolve_original(keyword: str) -> str | None:
    key = str(keyword or "").strip()
    if not key:
        return None
    exact = _original_for_region(key)
    if exact:
        return exact
    for row in store.rows(CENSUS):
        if str(row.get("普查区域", "")) == key:
            return _original_for_region(key) or key
    # 模糊兜底：旧名片段也能命中原样区
    for row in section_rows():
        original = str(row.get("原样区", ""))
        if key in original or (original and original in key):
            return original
    for row in section_rows():
        if key in str(row.get("调查区域", "")):
            return str(row.get("原样区", ""))
    return None


def locate(
    census_id: int | None = None,
    keyword: str | None = None,
    section_no: str | None = None,
) -> dict[str, Any]:
    """历史样区复查定位。

    三个入口殊途同归：旧普查记录、原样区旧名、分片新编号，
    都能找到分片真实位置及可办理的复查。
    """
    entrance = ""
    original: str | None = None

    if census_id is not None:
        census = store.find(CENSUS, int(census_id))
        if census is None:
            return {"ok": False, "message": f"普查记录 {census_id} 不存在，无法定位历史样区"}
        entrance = "旧普查记录"
        original = _original_for_region(str(census.get("普查区域", ""))) or str(census.get("普查区域", ""))
    elif section_no:
        entrance = "新编号"
        row = find_section(str(section_no))
        if row is None:
            return {"ok": False, "message": f"新编号「{section_no}」未找到对应复查分片"}
        original = str(row.get("原样区", ""))
    elif keyword:
        entrance = "旧名"
        original = _resolve_original(str(keyword))
        if original is None:
            return {"ok": False, "message": f"按旧名「{keyword}」未定位到历史样区复查记录"}
    else:
        return {"ok": False, "message": "请提供旧普查记录、原样区旧名或分片新编号之一进行定位"}

    sections = [row for row in section_rows() if str(row.get("原样区", "")) == original]
    history = [row for row in store.rows(CENSUS) if str(row.get("普查区域", "")) == original]
    total = 0
    for row in history:
        try:
            total += int(str(row.get("目击数量", "0")) or 0)
        except ValueError:
            continue

    return {
        "ok": True,
        "message": f"已定位历史样区「{original}」",
        "搜索入口": entrance,
        "原样区": original,
        "历史普查": [
            {
                "id": row.get("id"),
                "普查区域": row.get("普查区域"),
                "目标物种": row.get("目标物种"),
                "调查方法": row.get("调查方法"),
                "目击数量": row.get("目击数量"),
                "普查人": row.get("普查人"),
                "普查日期": row.get("普查日期"),
                "status": row.get("status"),
            }
            for row in history
        ],
        "历史总数": total,
        "数量归属说明": f"历史总数{total}只仍归整块原样区「{original}」，不复制成各分片各{total}只",
        "分片": [_section_view(row) for row in sections],
        "仍可接手范围": available_sections(original),
    }


def claim(
    group: str,
    section_no: str | None = None,
    area: str | None = None,
    section: str | None = None,
    source: str | None = None,
) -> tuple[dict[str, Any] | None, str]:
    """取得样区接领凭据（预约）。多组可各持凭据，实际接领人唯一。"""
    group = str(group or "").strip()
    if not group:
        return None, "请填写接领组"
    row = None
    if section_no:
        row = find_section(str(section_no))
    if row is None and area:
        for candidate in section_rows():
            if str(candidate.get("原样区", "")) == str(area) and (
                not section or str(candidate.get("分片名称", "")) == str(section)
            ):
                row = candidate
                break
        if row is None:
            row = find_section(str(area))
    if row is None:
        return None, "未找到可接领的复查分片，请先进行历史样区复查定位"

    origin = str(source or "").strip() or (SOURCE_NEW_NO if section_no else SOURCE_OLD_NAME)
    if origin not in SOURCES:
        return None, f"凭据来源须为「{'」或「'.join(SOURCES)}」"

    with store.edit(HABITAT):
        current = store.find(HABITAT, int(row["id"]))
        approved = _approved_credential(current)
        if approved and approved.get("接领组") != group:
            return None, (
                f"「{current.get('分片名称')}」已由「{approved.get('接领组')}」实际接领"
                f"（现场已批准进场），同一分片只能有一个实际接领人；"
                f"{_available_text(str(current.get('原样区', '')))}"
            )
        existing = _credential_of(current, group)
        if existing is not None:
            return existing, f"{group}已持有「{current.get('调查区域')}」样区接领凭据（{existing.get('凭据编号')}）"

        creds = _credentials(current)
        cred = {
            "凭据编号": f"PJ-{current.get('分片编号')}-{len(creds) + 1:02d}",
            "接领组": group,
            "来源": origin,
            "进场状态": ENTRY_BOOKED,
            "回执状态": RECEIPT_PENDING,
            "观察状态": WATCH_NONE,
            "预约时间": _now(),
            "进场时间": "",
        }
        creds.append(cred)
        current["凭据列表"] = creds
        return cred, (
            f"{group}已取得「{current.get('调查区域')}」样区接领凭据"
            f"（{cred['凭据编号']}，{origin}），待现场批准进场"
        )


def enter(section_no: str, group: str, receipt_ok: bool = True) -> tuple[dict[str, Any] | None, str]:
    """栖息地工作台签进场；回执传回普查可能成功也可能传输失败。"""
    group = str(group or "").strip()
    row = find_section(str(section_no or ""))
    if row is None:
        return None, f"分片「{section_no}」未找到对应复查记录"

    with store.edit(HABITAT):
        current = store.find(HABITAT, int(row["id"]))
        cred = _credential_of(current, group)
        if cred is None:
            return None, f"{group}尚未取得「{current.get('调查区域')}」样区接领凭据，请先预约接领再签进场"
        approved = _approved_credential(current)
        if approved and approved.get("接领组") != group:
            return None, (
                f"现场已批准「{approved.get('接领组')}」进场，同一分片只能有一个实际接领人，"
                f"{group}的进场与已批准进场冲突；"
                f"{_available_text(str(current.get('原样区', '')))}"
            )

        creds = _credentials(current)
        for item in creds:
            if item.get("凭据编号") == cred.get("凭据编号"):
                item["进场状态"] = ENTRY_APPROVED
                item["进场时间"] = item.get("进场时间") or _now()
                item["回执状态"] = RECEIPT_OK if receipt_ok else RECEIPT_FAILED
                cred = item
                break
        current["凭据列表"] = creds

        receipt_note = "回执已传回普查" if receipt_ok else "回执传输失败，普查侧以栖息地复查记录为准"
        return cred, (
            f"{group}已在栖息地工作台签「{current.get('调查区域')}」进场，"
            f"成为实际接领人（{receipt_note}）"
        )


def observe(section_no: str, group: str) -> tuple[dict[str, Any] | None, str]:
    """按现场进场单开始观察；只有预约时观察也随凭据保留，不会被别组执行抹掉。"""
    group = str(group or "").strip()
    row = find_section(str(section_no or ""))
    if row is None:
        return None, f"分片「{section_no}」未找到对应复查记录"

    with store.edit(HABITAT):
        current = store.find(HABITAT, int(row["id"]))
        cred = _credential_of(current, group)
        if cred is None:
            return None, f"{group}尚未取得「{current.get('调查区域')}」样区接领凭据，无法开始观察"
        approved = _approved_credential(current)
        if approved and approved.get("接领组") != group:
            return None, (
                f"「{current.get('分片名称')}」现场已批准「{approved.get('接领组')}」进场，"
                f"{group}不能在其分片开始观察"
            )

        creds = _credentials(current)
        for item in creds:
            if item.get("凭据编号") == cred.get("凭据编号"):
                item["观察状态"] = WATCH_DOING
                cred = item
                break
        current["凭据列表"] = creds

        if cred.get("进场状态") == ENTRY_APPROVED:
            return cred, f"{group}已按现场进场单开始「{current.get('调查区域')}」观察"
        return cred, f"{group}已开始「{current.get('调查区域')}」观察（现场尚未批准进场，观察随预约保留）"


def holder(section_no: str) -> dict[str, Any]:
    """从栖息地的复查记录查得实际进场单位（两种情形下都以此为准）。"""
    row = find_section(str(section_no or ""))
    if row is None:
        return {"ok": False, "message": f"分片「{section_no}」未找到对应复查记录"}
    approved = _approved_credential(row)
    creds = _credentials(row)
    result = {
        "ok": True,
        "分片编号": row.get("分片编号"),
        "分片名称": row.get("分片名称"),
        "调查区域": row.get("调查区域"),
        "真实位置": row.get("真实位置"),
        "实际接领组": approved.get("接领组") if approved else None,
        "进场状态": approved.get("进场状态") if approved else "尚未批准进场",
        "回执状态": approved.get("回执状态") if approved else RECEIPT_PENDING,
        "观察状态": approved.get("观察状态") if approved else (
            WATCH_DOING if any(c.get("观察状态") == WATCH_DOING for c in creds) else WATCH_NONE
        ),
        "预约组": [str(c.get("接领组", "")) for c in creds],
        "复查记录": {"module": HABITAT, "id": row.get("id"), "status": row.get("status")},
    }
    if approved:
        result["message"] = (
            f"实际进场单位为「{approved.get('接领组')}」（来源：栖息地复查记录#{row.get('id')}，"
            f"{result['回执状态']}）"
        )
    else:
        booked = "、".join(result["预约组"]) or "无"
        result["message"] = (
            f"现场尚未批准进场，当前仅有预约（{booked}）；"
            f"来源：栖息地复查记录#{row.get('id')}"
        )
    return result


def check_census_execution(region: str, remark: str, operator: str) -> tuple[bool | None, str]:
    """种群普查「执行普查」对历史样区分片的现场凭据校验。

    返回 (None, "") 表示该区域不是拆分分片，不追加约束；
    否则返回 (是否允许执行, 说明)。
    """
    row = find_section(region, remark)
    if row is None:
        return None, ""
    operator = str(operator or "").strip()
    creds = _credentials(row)
    if not creds:
        return False, (
            f"普查区域「{region}」为历史样区分片（{row.get('分片编号')}），缺现场凭据，"
            f"不能直接执行新普查；请先在栖息地复查记录#{row.get('id')}办理样区接领"
        )
    approved = _approved_credential(row)
    if approved and approved.get("接领组") != operator:
        return False, (
            f"「{row.get('分片名称')}」现场已批准「{approved.get('接领组')}」进场，"
            f"实际接领人为「{approved.get('接领组')}」，{operator}的执行与其冲突，"
            f"且不能消去对方已取得的办理资格；"
            f"{_available_text(str(row.get('原样区', '')))}"
        )
    mine = _credential_of(row, operator)
    if mine is None:
        return False, (
            f"{operator}尚未取得「{row.get('调查区域')}」样区接领凭据（现场凭据），"
            f"请先办理接领预约再执行普查"
        )
    if approved and approved.get("接领组") == operator:
        note = "回执已回传" if approved.get("回执状态") == RECEIPT_OK else "回执传输失败，以复查记录为准"
        return True, f"（实际接领人{operator}凭现场进场回执续报，{note}）"
    return True, "（现场尚未批准进场，持预约凭据先行执行，已开始的观察不受影响）"
