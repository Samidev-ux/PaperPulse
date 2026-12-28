from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from server.core.clock import utc_now
from server.core.encryption import SecretCipher
from server.models import Paper, Source, User


def attempt(client: TestClient, password: str) -> int:
    body = {"email": "new@example.com", "password": password}
    return client.post("/api/auth/login", json=body).status_code


def register(client: TestClient) -> None:
    account = {"username": "newbie", "email": "new@example.com", "password": "Strong@123"}
    client.post("/api/auth/register", json=account)


def test_five_wrong_passwords_lock_the_account_for_a_while(
    client: TestClient, session: Session
) -> None:
    register(client)

    assert [attempt(client, "wrong") for _ in range(5)] == [401] * 5
    assert attempt(client, "Strong@123") == 429

    user = session.query(User).filter_by(email="new@example.com").one()
    user.locked_until = utc_now() - timedelta(seconds=1)
    session.commit()
    assert attempt(client, "Strong@123") == 200


def test_a_successful_login_starts_the_count_again(client: TestClient, seeded: Session) -> None:
    register(client)

    codes = [attempt(client, password) for password in (["wrong"] * 4 + ["Strong@123"]) * 2]

    assert codes == ([401] * 4 + [200]) * 2


def test_api_keys_are_stored_encrypted_and_shown_masked(
    client: TestClient, admin_headers: dict[str, str], seeded: Session
) -> None:
    source_id = seeded.query(Source).first().id  # type: ignore[union-attr]

    reply = client.put(
        f"/api/admin/sources/{source_id}", json={"apiKey": "secret-1234"}, headers=admin_headers
    )

    assert reply.json()["apiKey"] == "****1234"
    seeded.expire_all()
    stored = seeded.get_one(Source, source_id).api_key
    assert stored.startswith("enc:")
    assert "secret" not in stored


def test_a_changed_secret_does_not_crash_and_old_plain_keys_still_work() -> None:
    stored = SecretCipher("first").encrypt("key")

    assert SecretCipher("first").decrypt(stored) == "key"
    assert SecretCipher("second").decrypt(stored) == ""
    assert SecretCipher("first").decrypt("plain") == "plain"


def test_likes_ratings_and_saved_papers_can_be_taken_back(
    client: TestClient, user_headers: dict[str, str], seeded: Session
) -> None:
    source = seeded.query(Source).first()
    assert source
    seeded.add(
        Paper(
            external_id="1",
            source_id=source.id,
            title="T",
            abstract="A",
            published_at=utc_now(),
            paper_url="https://arxiv.org/abs/1",
        )
    )
    seeded.commit()
    client.put("/api/papers/1/reaction", json={"kind": "LIKE"}, headers=user_headers)
    client.put("/api/papers/1/rating", json={"stars": 4, "review": "ok"}, headers=user_headers)
    client.post("/api/reading-list", json={"paperId": 1}, headers=user_headers)

    urls = ["/api/papers/1/reaction", "/api/papers/1/rating", "/api/reading-list/1"]
    codes = [client.delete(url, headers=user_headers).status_code for url in urls * 2]

    assert codes == [200] * 6  # the second round finds nothing and still succeeds
    detail = client.get("/api/papers/1", headers=user_headers).json()
    mine = [detail[key] for key in ("myReaction", "myStars", "myReview", "readingStatus")]
    assert mine == [None] * 4
    assert (detail["likes"], detail["ratingCount"]) == (0, 0)
    assert client.delete("/api/papers/99/reaction", headers=user_headers).status_code == 404
