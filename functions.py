import os
from datetime import datetime, timezone

from notion_client import query_database, create_page, update_page


def _get_database_id() -> str:
    return os.environ["DATABASE_ID"]


def _get_most_recent_row() -> dict | None:
    rows = query_database(
        _get_database_id(),
        sorts=[{"property": "timestamp", "direction": "descending"}],
        page_size=1,
    )
    return rows[0] if rows else None


def _read_select(page: dict, prop: str) -> str | None:
    val = page["properties"][prop]["select"]
    return val["name"] if val else None


def _read_multi_select(page: dict, prop: str) -> list[str]:
    vals = page["properties"][prop]["multi_select"]
    return [v["name"] for v in vals]


def _read_date(page: dict, prop: str) -> str | None:
    val = page["properties"][prop]["date"]
    return val["start"] if val else None


def stop():
    row = _get_most_recent_row()
    if row is None:
        print("[stop] No rows in database. No action taken.")
        return

    end_time = _read_date(row, "end_time")
    if end_time is not None:
        print("[stop] Most recent row already closed. No action taken.")
        return

    now = datetime.now(timezone.utc).isoformat()
    current_state = _read_select(row, "current_state")
    props = {
        "end_time": {"date": {"start": now}},
    }
    if current_state is not None:
        props["next_state"] = {"select": {"name": current_state}}

    page_id = row["id"]
    update_page(page_id, props)
    print(f"[stop] Closed row id={page_id}: end_time={now}")


def add_activity(activities: list[str]):
    stop()
    now = datetime.now(timezone.utc).isoformat()
    multi_select = [{"name": a} for a in activities]
    properties = {
        "activity": {"multi_select": multi_select},
        "timestamp": {"date": {"start": now}},
        "current_state": {"select": None},
        "next_state": {"select": None},
        "end_time": {"date": None},
    }
    create_page(_get_database_id(), properties)
    label = ", ".join(activities)
    print(f"[add_activity] New row created: activity=[{label}], timestamp={now}")


def set_state(current_state: str):
    row = _get_most_recent_row()
    if row is None:
        raise RuntimeError("set_state called but no rows exist in database.")

    existing = _read_select(row, "current_state")
    if existing is not None:
        raise RuntimeError(
            f"set_state called but most recent row already has current_state={existing}. "
            "Use transition_state() instead."
        )

    page_id = row["id"]
    update_page(page_id, {"current_state": {"select": {"name": current_state}}})
    print(f"[set_state] Updated row id={page_id}: current_state={current_state}")


def transition_state(current_state: str):
    row = _get_most_recent_row()
    if row is None:
        raise RuntimeError("transition_state called but no rows exist in database.")

    activities = _read_multi_select(row, "activity")
    if not activities:
        raise RuntimeError("transition_state called but most recent row has no activity.")

    row_id = row["id"]
    stop()

    now = datetime.now(timezone.utc).isoformat()
    multi_select = [{"name": a} for a in activities]
    properties = {
        "activity": {"multi_select": multi_select},
        "timestamp": {"date": {"start": now}},
        "current_state": {"select": {"name": current_state}},
        "next_state": {"select": None},
        "end_time": {"date": None},
    }
    create_page(_get_database_id(), properties)
    label = ", ".join(activities)
    print(f"[transition_state] Closed row id={row_id}, opened new row: activity=[{label}], current_state={current_state}")
