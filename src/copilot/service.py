import sqlite3
from datetime import date
from src.rag.retrieval import retrieve
from src.copilot.query_registry import execute_allowlisted

ALLOWED_METRICS = {
    "delayed": "delayed",
    "sla": "sla",
    "breach": "sla",
    "exception": "exception",
    "store": "store",
}

def answer(question):
    lowered = question.lower()
    counts = execute_allowlisted("counts")[0]
    total = counts["total_orders"]
    breached = counts["breached_orders"]
    at_risk = counts["at_risk_orders"]
    active = counts["active_exceptions"]
    delivered = counts["delivered_orders"]

    breach_rate = breached / total * 100 if total else 0
    sources = []
    facts = []
    recommendations = []

    if "delayed" in lowered:
        facts.append(
            f"The database contains {breached + at_risk} orders marked Breached or At Risk "
            "for SLA delivery risk."
        )
    if "sla" in lowered or "breach" in lowered:
        facts.append(f"The current SLA breach rate is {breach_rate:.1f}% ({breached} of {total} synthetic orders).")
        recommendations.append("Investigate breached orders first, then orders currently marked At Risk.")
    if "on-time" in lowered or "on time" in lowered:
        on_time = execute_allowlisted("on_time_rate")[0]
        on_time_rate = on_time["on_time_orders"] / on_time["delivered_orders"] * 100 if on_time["delivered_orders"] else 0
        facts.append(
            f"The on-time metric is {on_time_rate:.1f}% "
            f"({on_time['on_time_orders']} on-time of {on_time['delivered_orders']} delivered synthetic orders)."
        )
    if "exception" in lowered or "store" in lowered:
        facts.append(f"There are {active} active synthetic exceptions.")
        if "store" in lowered:
            rows = execute_allowlisted("store_exceptions")
            if rows:
                ranking = ", ".join(f"{row['store_id']} ({row['exception_count']})" for row in rows)
                facts.append(f"Highest-current exception-frequency stores: {ranking}.")
        if "reason" in lowered or "main" in lowered:
            rows = execute_allowlisted("exception_reasons")
            if rows:
                ranking = ", ".join(f"{row['exception_type']} ({row['exception_count']})" for row in rows)
                facts.append(f"Exception reason counts: {ranking}.")
        recommendations.append("Review assignment coverage and unresolved exception severity before operational changes.")
    if "how many orders" in lowered:
        facts.append(f"The database contains {total} synthetic orders, of which {delivered} are marked Delivered.")
    if "first" in lowered or "attention" in lowered or "priority" in lowered:
        rows = execute_allowlisted("priority_stores")
        if rows:
            ranking = ", ".join(
                f"{row['store_id']} (risk={row['risk_orders']}, exceptions={row['exception_count']})"
                for row in rows
            )
            facts.append(f"Highest composite attention stores: {ranking}.")
            recommendations.append("Start with the highest-ranked store, verify data freshness, and review its risk/exception evidence.")

    if not facts:
        facts.append(
            f"Evidence available: {total} synthetic orders, {breached} breached orders, "
            f"{at_risk} at-risk orders, and {active} active exceptions."
        )

    rag = retrieve(question)
    if rag:
        sources.extend(f"{chunk['title']} - {chunk['section']}" for chunk in rag)
        facts.append("Relevant retrieved knowledge was found; review it below before taking action.")
    if recommendations:
        facts.append("Recommended investigation: " + " ".join(recommendations))
    facts.append("Assumption: all displayed values come from current synthetic/demo application data.")

    return {
        "answer": " ".join(facts),
        "sources": sources,
        "assumptions": [
            "Data is synthetic.",
            "No current-time filtering is applied unless supported by the query.",
            "Recommendations are investigation suggestions, not approved operational actions.",
        ],
    }
