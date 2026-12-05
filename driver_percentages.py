from __future__ import annotations

import pandas as pd

STATUS_IN_DELIVERY = "قيد التوصيل"
STATUS_DEFERRED = "المؤجل"
STATUS_RETURNED = "الراجع"
STATUS_DELIVERED = "تم التسليم"

ALL_STATUSES = (
    STATUS_IN_DELIVERY,
    STATUS_DEFERRED,
    STATUS_RETURNED,
    STATUS_DELIVERED,
)


def _normalize_driver_name(name: object) -> str:
    return " ".join(str(name).split())


def _rounded_percentage(rate: float, numerator: int | None = None, denominator: int | None = None) -> float:
    if denominator is not None and denominator > 0 and numerator is not None:
        if numerator <= 0:
            return 0.0
        if numerator >= denominator:
            return 100.0
        rounded = round(rate, 1)
        if rounded >= 100.0:
            return 99.9
        if rounded <= 0.0:
            return 0.1
        return rounded
    return round(max(0.0, min(100.0, rate)), 1)


def format_percentage(
    rate: float,
    numerator: int | None = None,
    denominator: int | None = None,
) -> str:
    """Format a 0-100 percentage cleanly (e.g., 100%, 85.5%, 0%)."""
    rounded = _rounded_percentage(rate, numerator=numerator, denominator=denominator)
    text = f"{rounded:.1f}".rstrip("0").rstrip(".")
    return f"{text}%"


def build_driver_percentage_rows(
    all_processed: dict,
    search_query: str = "",
    sort_mode: str = "rate_desc",
) -> list[dict]:
    """
    Aggregate order counts per driver across all statuses and compute
    each driver's delivery percentage out of 100% (تم التسليم ÷ إجمالي طلباته × 100%).
    """
    aggregated: dict[str, dict[str, int]] = {}

    for status in ALL_STATUSES:
        status_data = all_processed.get(status)
        if not status_data:
            continue
        for raw_name, info in status_data.items():
            name = _normalize_driver_name(raw_name)
            if not name:
                continue
            if name not in aggregated:
                aggregated[name] = {s: 0 for s in ALL_STATUSES}
            aggregated[name][status] += int(info.get("count", 0))

    query = search_query.strip().lower() if search_query else ""
    rows: list[dict] = []

    for name, counts in aggregated.items():
        if query and query not in name.lower():
            continue
        delivered = counts[STATUS_DELIVERED]
        in_delivery = counts[STATUS_IN_DELIVERY]
        deferred = counts[STATUS_DEFERRED]
        returned = counts[STATUS_RETURNED]
        total = delivered + in_delivery + deferred + returned
        raw_rate = (delivered / total * 100.0) if total > 0 else 0.0
        display_rate = _rounded_percentage(raw_rate, numerator=delivered, denominator=total)
        rows.append(
            {
                "name": name,
                "delivered": delivered,
                "in_delivery": in_delivery,
                "deferred": deferred,
                "returned": returned,
                "total": total,
                "raw_rate": raw_rate,
                "rate": display_rate,
                "rate_text": format_percentage(raw_rate, numerator=delivered, denominator=total),
            }
        )

    if sort_mode == "rate_asc":
        rows.sort(key=lambda r: (r["raw_rate"], r["delivered"], -r["total"], r["name"]))
    elif sort_mode == "name_asc":
        rows.sort(key=lambda r: r["name"])
    else:
        rows.sort(key=lambda r: (-r["raw_rate"], -r["delivered"], -r["total"], r["name"]))

    return rows


def summarize_percentage_rows(rows: list[dict]) -> dict:
    """Compute overall delivery percentage metrics across the given driver rows."""
    if not rows:
        return {
            "driver_count": 0,
            "total_orders": 0,
            "total_delivered": 0,
            "total_in_delivery": 0,
            "total_deferred": 0,
            "total_returned": 0,
            "overall_rate": 0.0,
            "overall_rate_text": "0%",
            "perfect_count": 0,
            "top_driver_name": "---",
            "top_driver_rate_text": "0%",
        }

    total_orders = sum(r["total"] for r in rows)
    total_delivered = sum(r["delivered"] for r in rows)
    total_in_delivery = sum(r["in_delivery"] for r in rows)
    total_deferred = sum(r["deferred"] for r in rows)
    total_returned = sum(r["returned"] for r in rows)
    raw_overall = (total_delivered / total_orders * 100.0) if total_orders > 0 else 0.0
    overall_rate = _rounded_percentage(
        raw_overall, numerator=total_delivered, denominator=total_orders
    )
    overall_rate_text = format_percentage(
        raw_overall, numerator=total_delivered, denominator=total_orders
    )
    perfect_count = sum(1 for r in rows if r["total"] > 0 and r["delivered"] == r["total"])
    top_driver = max(rows, key=lambda r: (r["raw_rate"], r["delivered"], r["total"]))

    return {
        "driver_count": len(rows),
        "total_orders": total_orders,
        "total_delivered": total_delivered,
        "total_in_delivery": total_in_delivery,
        "total_deferred": total_deferred,
        "total_returned": total_returned,
        "overall_rate": overall_rate,
        "overall_rate_text": overall_rate_text,
        "perfect_count": perfect_count,
        "top_driver_name": top_driver["name"],
        "top_driver_rate_text": top_driver["rate_text"],
    }


def build_percentage_text_output(
    rows: list[dict],
    title: str = "نتائج المندوبين من 100%",
    include_details: bool = False,
    active_statuses: tuple[str, ...] | None = None,
) -> str:
    """Build copyable Arabic plain-text output for 100% delivery rate results."""
    if not rows:
        return "لا توجد نتائج مطابقة."

    summary = summarize_percentage_rows(rows)
    lines = [
        f"★ {title} ★",
        "=" * 22,
        f"النسبة الإجمالية: {summary['overall_rate_text']} ({summary['total_delivered']} / {summary['total_orders']})",
        "-" * 22,
    ]

    for row in rows:
        lines.append(row["name"])
        if include_details:
            lines.append(
                f"نسبة التسليم: {row['rate_text']} ({row['delivered']} / {row['total']})"
            )
            status_pairs = (
                (STATUS_DELIVERED, row["delivered"]),
                (STATUS_IN_DELIVERY, row["in_delivery"]),
                (STATUS_DEFERRED, row["deferred"]),
                (STATUS_RETURNED, row["returned"]),
            )
            detail_parts = []
            for label, count in status_pairs:
                should_show = (
                    label == STATUS_DELIVERED
                    or (active_statuses is not None and label in active_statuses)
                    or (active_statuses is None and count > 0)
                )
                if should_show:
                    detail_parts.append(f"{label}: {count}")
            if detail_parts:
                lines.append(" | ".join(detail_parts))
        else:
            lines.append(f"{row['rate_text']} ({row['delivered']} / {row['total']})")
        lines.append("-" * 15)

    return "\n".join(lines)


def build_percentage_dataframe(rows: list[dict]) -> pd.DataFrame:
    """Convert driver percentage rows into a display-ready DataFrame."""
    columns = [
        "المندوب",
        "نسبة التسليم %",
        "تم التسليم",
        "قيد التوصيل",
        "المؤجل",
        "الراجع",
        "إجمالي الطلبات",
    ]
    if not rows:
        return pd.DataFrame(columns=columns)

    records = [
        {
            "المندوب": r["name"],
            "نسبة التسليم %": r["rate"],
            "تم التسليم": r["delivered"],
            "قيد التوصيل": r["in_delivery"],
            "المؤجل": r["deferred"],
            "الراجع": r["returned"],
            "إجمالي الطلبات": r["total"],
        }
        for r in rows
    ]
    return pd.DataFrame(records, columns=columns)
