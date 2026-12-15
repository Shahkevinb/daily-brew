"""Integration tests for all Flask web and API routes."""


def test_product_pages_render_from_json_and_handle_404(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"Daily Brew Classic Cold Brew" in home.data

    p1 = client.get("/products/classic-cold-brew")
    assert p1.status_code == 200
    assert b"540" in p1.data
    assert b"600" in p1.data

    p2 = client.get("/products/hazelnut-cold-brew")
    assert p2.status_code == 200
    assert b"Hazelnut Cold Brew" in p2.data

    missing = client.get("/products/does-not-exist")
    assert missing.status_code == 404


def test_dubai_uae_arabic_rtl_rendering(client):
    resp = client.get("/products/classic-cold-brew?country=uae&lang=ar")
    assert resp.status_code == 200
    assert b'dir="rtl"' in resp.data
    assert b"AED" in resp.data
    assert b"DUBAI20" in resp.data


def test_chat_api_validation_and_skip_llm(client):
    bad = client.post("/api/chat", json={"question": ""})
    assert bad.status_code == 400

    skip_res = client.post("/api/chat", json={"question": "Where is my order?"})
    assert skip_res.status_code == 200
    data = skip_res.get_json()
    assert data["ok"] is True
    assert data["meta"]["skipped_llm"] is True
    assert data["meta"]["input_tokens"] == 0


def test_support_routes_and_search_api(client):
    page = client.get("/support?q=9876500011")
    assert page.status_code == 200
    assert b"Asha R" in page.data
    assert b"DB10231" in page.data
    assert b"Cold Brew 6-pack" in page.data
    assert b"built-in method items" not in page.data

    api_ok = client.get("/api/support/search?q=DB10231")
    assert api_ok.status_code == 200
    assert api_ok.get_json()["customer_name"] == "Asha R"

    api_bad = client.get("/api/support/search?q=")
    assert api_bad.status_code == 400


def test_analytics_route(client):
    resp = client.get("/analytics")
    assert resp.status_code == 200
    api_resp = client.get("/api/analytics/summary")
    assert api_resp.status_code == 200
    assert "status" in api_resp.get_json()
