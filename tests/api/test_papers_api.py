from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from server.models import Paper

Headers = dict[str, str]


@pytest.fixture
def papers(seeded: Session) -> None:
    """Paper 1 is older but cited; paper 2 is newer."""
    for number, day, citations, title in [
        (1, 1, 50, "Graph retrieval at 100% recall"),
        (2, 10, 0, "Robot grasping"),
    ]:
        seeded.add(
            Paper(
                external_id=str(number),
                source_id=1,
                title=title,
                abstract="An abstract.",
                published_at=datetime(2026, 12, day, tzinfo=UTC),
                category_id=number,
                citation_count=citations,
                paper_url=f"https://arxiv.org/abs/{number}",
            )
        )
    seeded.commit()


def ids(client: TestClient, headers: Headers, **params: Any) -> list[int]:
    response = client.get("/api/papers", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return [item["paperId"] for item in response.json()["items"]]


@pytest.mark.usefixtures("papers")
def test_filters_sorting_and_paging(client: TestClient, user_headers: Headers) -> None:
    assert ids(client, user_headers, sort="newest") == [2, 1]
    assert ids(client, user_headers, sort="most_cited") == [1, 2]
    assert ids(client, user_headers, q="ROBOT") == [2]
    assert ids(client, user_headers, q="100%") == [1]  # % is text, not a wildcard
    assert ids(client, user_headers, q="1_0") == []
    assert ids(client, user_headers, **{"from": "2026-12-10", "to": "2026-12-10"}) == [2]
    assert ids(client, user_headers, categoryId=1) == [1]
    assert ids(client, user_headers, sort="newest", page=2, pageSize=1) == [1]
    assert ids(client, user_headers, page=9) == []


def test_reversed_date_range_is_rejected(client: TestClient, user_headers: Headers) -> None:
    params = {"from": "2026-12-10", "to": "2026-12-01"}
    assert client.get("/api/papers", params=params, headers=user_headers).status_code == 422


def test_papers_need_a_login(client: TestClient) -> None:
    assert client.get("/api/papers").status_code == 401


@pytest.mark.usefixtures("papers")
def test_rating_again_replaces_the_old_one(client: TestClient, user_headers: Headers) -> None:
    for stars in (2, 5):
        client.put("/api/papers/2/rating", json={"stars": stars}, headers=user_headers)
    client.put("/api/papers/2/reaction", json={"kind": "LIKE"}, headers=user_headers)
    client.put("/api/papers/2/reaction", json={"kind": "DISLIKE"}, headers=user_headers)
    paper = client.get("/api/papers/2", headers=user_headers).json()

    assert (paper["ratingCount"], paper["averageStars"], paper["myStars"]) == (1, 5.0, 5)
    assert (paper["likes"], paper["dislikes"]) == (0, 1)
    assert ids(client, user_headers, sort="top_rated") == [2, 1]


@pytest.mark.usefixtures("papers")
def test_bad_rating_and_unknown_paper(client: TestClient, user_headers: Headers) -> None:
    bad = client.put("/api/papers/1/rating", json={"stars": 6}, headers=user_headers)
    assert bad.status_code == 422
    assert client.get("/api/papers/99", headers=user_headers).status_code == 404
    missing = client.post("/api/reading-list", json={"paperId": 99}, headers=user_headers)
    assert missing.status_code == 404


@pytest.mark.usefixtures("papers")
def test_reading_list(client: TestClient, user_headers: Headers, admin_headers: Headers) -> None:
    def save() -> int:
        body = {"paperId": 1}
        return client.post("/api/reading-list", json=body, headers=user_headers).status_code

    def change(status: str) -> int:
        body = {"status": status}
        return client.patch("/api/reading-list/1", json=body, headers=user_headers).status_code

    assert (save(), save()) == (201, 409)
    assert change("DONE") == 422  # cannot skip Reading
    assert (change("READING"), change("DONE"), change("READING")) == (200, 200, 200)
    mine = client.get("/api/reading-list?status=READING", headers=user_headers).json()
    assert mine["total"] == 1
    assert client.get("/api/reading-list", headers=admin_headers).json()["total"] == 0
