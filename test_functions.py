import os
from unittest.mock import patch, MagicMock
import pytest

from dotenv import load_dotenv
load_dotenv()
os.environ.setdefault("DATABASE_ID", "mock-db-id")
os.environ.setdefault("NOTION_TOKEN", "mock-token")

from functions import add_activity, set_state, transition_state, stop


# --- Helpers to build mock page objects ---

def make_page(page_id="page-1", activities=None, current_state=None, next_state=None, end_time=None, timestamp="2026-01-01T17:00:00+00:00"):
    if activities is None:
        activities = ["coding"]
    return {
        "id": page_id,
        "properties": {
            "activity": {"multi_select": [{"name": a} for a in activities]},
            "current_state": {"select": {"name": current_state} if current_state else None},
            "next_state": {"select": {"name": next_state} if next_state else None},
            "end_time": {"date": {"start": end_time} if end_time else None},
            "timestamp": {"date": {"start": timestamp}},
        },
    }


# --- Phase 1: Mock Tests ---

@patch("functions.update_page")
@patch("functions.query_database")
def test_stop_when_end_time_null(mock_query, mock_update):
    mock_query.return_value = [make_page(current_state="high_energy")]
    mock_update.return_value = {}

    stop()

    mock_update.assert_called_once()
    call_args = mock_update.call_args
    assert call_args[0][0] == "page-1"
    props = call_args[0][1]
    assert "end_time" in props
    assert props["end_time"]["date"]["start"] is not None
    assert props["next_state"]["select"]["name"] == "high_energy"


@patch("functions.update_page")
@patch("functions.query_database")
def test_stop_when_end_time_set(mock_query, mock_update):
    mock_query.return_value = [make_page(end_time="2026-01-01T18:00:00+00:00")]

    stop()

    mock_update.assert_not_called()


@patch("functions.update_page")
@patch("functions.query_database")
def test_set_state_when_null(mock_query, mock_update):
    mock_query.return_value = [make_page()]
    mock_update.return_value = {}

    set_state("high_energy")

    mock_update.assert_called_once()
    call_args = mock_update.call_args
    assert call_args[0][0] == "page-1"
    assert call_args[0][1]["current_state"]["select"]["name"] == "high_energy"


@patch("functions.update_page")
@patch("functions.query_database")
def test_set_state_when_not_null(mock_query, mock_update):
    mock_query.return_value = [make_page(current_state="high_energy")]

    with pytest.raises(RuntimeError, match="already has current_state=high_energy"):
        set_state("medium_energy")

    mock_update.assert_not_called()


@patch("functions.create_page")
@patch("functions.update_page")
@patch("functions.query_database")
def test_add_activity_calls_stop(mock_query, mock_update, mock_create):
    # First call (from stop inside add_activity): open row exists
    # Second call (from stop inside add_activity): same row returned
    mock_query.return_value = [make_page()]
    mock_update.return_value = {}
    mock_create.return_value = {}

    add_activity(["design"])

    # stop() should have called update_page to close the row
    mock_update.assert_called_once()


@patch("functions.create_page")
@patch("functions.update_page")
@patch("functions.query_database")
def test_add_activity_creates_correct_row(mock_query, mock_update, mock_create):
    mock_query.return_value = [make_page(end_time="2026-01-01T18:00:00+00:00")]
    mock_create.return_value = {}

    add_activity(["design"])

    mock_create.assert_called_once()
    call_args = mock_create.call_args
    props = call_args[0][1]
    assert props["activity"]["multi_select"] == [{"name": "design"}]
    assert props["current_state"]["select"] is None
    assert props["next_state"]["select"] is None
    assert props["end_time"]["date"] is None


@patch("functions.create_page")
@patch("functions.update_page")
@patch("functions.query_database")
def test_transition_state_copies_activity(mock_query, mock_update, mock_create):
    mock_query.return_value = [make_page(activities=["coding"], current_state="high_energy")]
    mock_update.return_value = {}
    mock_create.return_value = {}

    transition_state("medium_energy")

    mock_create.assert_called_once()
    call_args = mock_create.call_args
    props = call_args[0][1]
    assert props["activity"]["multi_select"] == [{"name": "coding"}]
    assert props["current_state"]["select"]["name"] == "medium_energy"


@patch("functions.create_page")
@patch("functions.update_page")
@patch("functions.query_database")
def test_transition_state_calls_stop(mock_query, mock_update, mock_create):
    mock_query.return_value = [make_page(current_state="high_energy")]
    mock_update.return_value = {}
    mock_create.return_value = {}

    transition_state("medium_energy")

    # stop() should have been called, which calls update_page
    mock_update.assert_called_once()


# --- Phase 2: Live Tests ---
# Run with: pytest test_functions.py -v -k live
# Requires TEST_DATABASE_ID in .env

def _get_test_db_id():
    from dotenv import load_dotenv
    load_dotenv()
    db_id = os.environ.get("TEST_DATABASE_ID")
    if not db_id:
        pytest.skip("TEST_DATABASE_ID not set in .env")
    return db_id


@pytest.mark.live
def test_full_sequence_live():
    from notion_client import query_database as raw_query, archive_page

    test_db_id = _get_test_db_id()
    created_ids = []

    # Override DATABASE_ID for this test
    original = os.environ.get("DATABASE_ID")
    os.environ["DATABASE_ID"] = test_db_id

    try:
        add_activity(["test_coding"])
        rows = raw_query(test_db_id, sorts=[{"property": "timestamp", "direction": "descending"}], page_size=1)
        assert len(rows) == 1
        created_ids.append(rows[0]["id"])
        assert rows[0]["properties"]["activity"]["multi_select"][0]["name"] == "test_coding"

        set_state("high_energy")
        rows = raw_query(test_db_id, sorts=[{"property": "timestamp", "direction": "descending"}], page_size=1)
        assert rows[0]["properties"]["current_state"]["select"]["name"] == "high_energy"

        transition_state("medium_energy")
        rows = raw_query(test_db_id, sorts=[{"property": "timestamp", "direction": "descending"}], page_size=2)
        created_ids.append(rows[0]["id"])
        # Most recent row should have medium_energy and same activity
        assert rows[0]["properties"]["current_state"]["select"]["name"] == "medium_energy"
        assert rows[0]["properties"]["activity"]["multi_select"][0]["name"] == "test_coding"
        # Previous row should be closed
        assert rows[1]["properties"]["end_time"]["date"] is not None
        assert rows[1]["properties"]["next_state"]["select"]["name"] == "high_energy"

        stop()
        rows = raw_query(test_db_id, sorts=[{"property": "timestamp", "direction": "descending"}], page_size=1)
        assert rows[0]["properties"]["end_time"]["date"] is not None

        # Idempotency: stop again should do nothing
        stop()

    finally:
        if original is not None:
            os.environ["DATABASE_ID"] = original
        elif "DATABASE_ID" in os.environ:
            del os.environ["DATABASE_ID"]
        # Cleanup
        for pid in created_ids:
            try:
                archive_page(pid)
            except Exception:
                pass
