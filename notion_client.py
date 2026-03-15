import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.notion.com/v1"


def get_headers() -> dict:
    token = os.environ["NOTION_TOKEN"]
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }


def query_database(database_id: str, sorts: list, page_size: int) -> list[dict]:
    url = f"{BASE_URL}/databases/{database_id}/query"
    payload = {"sorts": sorts, "page_size": page_size}
    resp = requests.post(url, headers=get_headers(), json=payload)
    resp.raise_for_status()
    return resp.json()["results"]


def create_page(database_id: str, properties: dict) -> dict:
    url = f"{BASE_URL}/pages"
    payload = {
        "parent": {"database_id": database_id},
        "properties": properties,
    }
    resp = requests.post(url, headers=get_headers(), json=payload)
    resp.raise_for_status()
    return resp.json()


def update_page(page_id: str, properties: dict) -> dict:
    url = f"{BASE_URL}/pages/{page_id}"
    resp = requests.patch(url, headers=get_headers(), json={"properties": properties})
    resp.raise_for_status()
    return resp.json()


def archive_page(page_id: str) -> dict:
    url = f"{BASE_URL}/pages/{page_id}"
    resp = requests.patch(url, headers=get_headers(), json={"archived": True})
    resp.raise_for_status()
    return resp.json()
