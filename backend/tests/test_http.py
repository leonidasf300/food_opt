"""Tests for the HTTP surface itself: routing, status codes, JSON bodies and CORS.

test_api.py calls create_plan() directly, which skips all of that. These go through
the ASGI app the way uvicorn does, with a minimal in-process client so no extra
dependency (httpx, which FastAPI's TestClient needs) is required.
"""

import asyncio
import json

import pytest

from food_opt import api
from food_opt.model import Recipe
from food_opt.shopping_list import RecipeIngredient

RECIPES = [
    Recipe(id="id-chicken", name="chicken_rice", cost=3.0, prep_time_minutes=25, nutrients={"calories": 600}),
    Recipe(id="id-lentil", name="lentil_soup", cost=1.5, prep_time_minutes=15, nutrients={"calories": 400}),
]
ORIGIN = "http://localhost:3000"


@pytest.fixture(autouse=True)
def stub_db(monkeypatch):
    monkeypatch.setattr(api, "fetch_recipes", lambda user_id=None: RECIPES)
    monkeypatch.setattr(api, "count_excluded_ingredients", lambda user_id: 0)
    monkeypatch.setattr(
        api,
        "fetch_recipe_ingredients",
        lambda recipes: {
            r.name: [RecipeIngredient(f"{r.name} base", 100.0, "bolsa 500 g", 500.0, 2000.0)] for r in recipes
        },
    )


def call(method: str, path: str, body: object = None, origin: str | None = ORIGIN):
    """Sends one request through the ASGI app; returns (status, headers, parsed JSON body)."""
    payload = b"" if body is None else json.dumps(body).encode()
    headers = [(b"host", b"localhost:8000"), (b"content-length", str(len(payload)).encode())]
    if body is not None:
        headers.append((b"content-type", b"application/json"))
    if origin:
        headers.append((b"origin", origin.encode()))
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("127.0.0.1", 50000),
        "server": ("localhost", 8000),
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": payload, "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(api.app(scope, receive, send))

    start = next(m for m in sent if m["type"] == "http.response.start")
    raw = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    response_headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return start["status"], response_headers, json.loads(raw) if raw else None


def plan_body(**overrides):
    body = {
        "num_days": 2,
        "nutrient_targets": {"calories": {"minimum": 1800, "maximum": 2200}},
        "weights": {"cost": 0.4, "variety": 0.3, "prep_time": 0.3},
    }
    body.update(overrides)
    return body


def test_health():
    status, _, body = call("GET", "/health")
    assert (status, body) == (200, {"status": "ok"})


def test_post_plans_returns_the_plan_as_json():
    status, headers, body = call("POST", "/plans", plan_body())

    assert status == 200
    assert headers["content-type"].startswith("application/json")
    assert body["status"] == "optimal"
    assert [day["day"] for day in body["days"]] == [0, 1]
    assert set(body) == {"status", "total_cost", "total_prep_time_minutes", "recipes_used", "days", "shopping_list"}
    assert body["shopping_list"][0].keys() == {
        "ingredient_name",
        "quantity_needed",
        "purchase_unit_label",
        "units_to_buy",
        "cost",
    }


def test_user_id_is_accepted_as_a_uuid_and_rejected_otherwise():
    status, _, _ = call("POST", "/plans", plan_body(user_id="11111111-1111-1111-1111-111111111111"))
    assert status == 200

    status, _, _ = call("POST", "/plans", plan_body(user_id="not-a-uuid"))
    assert status == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"num_days": 0},
        {"num_days": 15},
        {"num_days": ""},
        {"nutrient_targets": {"calories": {"minimum": 2000, "maximum": 1000}}},
    ],
)
def test_invalid_request_is_422_with_a_list_of_errors(overrides):
    status, _, body = call("POST", "/plans", plan_body(**overrides))

    assert status == 422
    # FastAPI's validation shape: the frontend's backendErrorText() relies on it.
    assert isinstance(body["detail"], list)
    assert all("msg" in error for error in body["detail"])


def test_weights_not_summing_to_one_is_422_with_a_text_detail():
    status, _, body = call("POST", "/plans", plan_body(weights={"cost": 0.9, "variety": 0.9, "prep_time": 0.9}))

    assert status == 422
    assert isinstance(body["detail"], str)


def test_infeasible_targets_are_422_with_a_text_detail():
    targets = {"calories": {"minimum": 10000, "maximum": 11000}}
    status, _, body = call("POST", "/plans", plan_body(nutrient_targets=targets))

    assert status == 422
    assert isinstance(body["detail"], str)


def test_error_responses_carry_cors_headers_so_the_browser_can_read_them():
    # Without the header the browser hides the response and the frontend can only say
    # "couldn't reach the backend" -- so every user-caused failure must keep it.
    targets = {"calories": {"minimum": 10000, "maximum": 11000}}
    for body in (plan_body(num_days=0), plan_body(nutrient_targets=targets)):
        status, headers, _ = call("POST", "/plans", body)
        assert status == 422
        assert headers.get("access-control-allow-origin") == ORIGIN


def test_cors_allows_the_frontend_origins_only():
    _, headers, _ = call("POST", "/plans", plan_body(), origin="https://food-opt.vercel.app")
    assert headers.get("access-control-allow-origin") == "https://food-opt.vercel.app"

    _, headers, _ = call("POST", "/plans", plan_body(), origin="https://example.com")
    assert "access-control-allow-origin" not in headers


def test_unknown_path_and_wrong_method():
    assert call("GET", "/nope")[0] == 404
    assert call("GET", "/plans")[0] == 405


USER_ID = "11111111-1111-1111-1111-111111111111"


def test_catalog_emptied_by_the_users_exclusions_is_422_with_a_text_detail_and_cors(monkeypatch):
    monkeypatch.setattr(api, "fetch_recipes", lambda user_id=None: [])
    monkeypatch.setattr(api, "count_excluded_ingredients", lambda user_id: 3 if user_id == USER_ID else 0)

    status, headers, body = call("POST", "/plans", plan_body(user_id=USER_ID))

    assert status == 422
    assert isinstance(body["detail"], str)
    assert "3" in body["detail"]
    assert headers.get("access-control-allow-origin") == ORIGIN


def test_empty_catalog_without_exclusions_is_still_a_server_error(monkeypatch):
    # Nothing the user did caused it (e.g. an unseeded database), so not a 4xx.
    monkeypatch.setattr(api, "fetch_recipes", lambda user_id=None: [])

    status, _, body = call("POST", "/plans", plan_body(user_id=USER_ID))

    assert status == 500
    assert body["detail"] == "No recipes available"
