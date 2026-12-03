def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_asset(client, server):
    assert server["id"] == 1
    assert server["status"] == "active"
    assert server["ip_address"] == "10.0.1.10"


def test_invalid_ip_rejected(client):
    r = client.post(
        "/assets",
        json={"hostname": "sw-01", "ip_address": "999.1.1.1", "type": "switch", "environment": "prod"},
    )
    assert r.status_code == 422


def test_invalid_hostname_rejected(client):
    r = client.post(
        "/assets",
        json={"hostname": "bad host!", "ip_address": "10.0.0.2", "type": "switch", "environment": "prod"},
    )
    assert r.status_code == 422


def test_duplicate_hostname_or_ip_conflict(client, server):
    r = client.post(
        "/assets",
        json={"hostname": "srv-web-01", "ip_address": "10.0.1.99", "type": "server", "environment": "dev"},
    )
    assert r.status_code == 409
    r = client.post(
        "/assets",
        json={"hostname": "srv-web-02", "ip_address": "10.0.1.10", "type": "server", "environment": "dev"},
    )
    assert r.status_code == 409


def test_ipv6_supported(client):
    r = client.post(
        "/assets",
        json={"hostname": "fw-01", "ip_address": "2001:db8::1", "type": "firewall", "environment": "prod"},
    )
    assert r.status_code == 201


def test_get_and_404(client, server):
    assert client.get(f"/assets/{server['id']}").json()["hostname"] == "srv-web-01"
    assert client.get("/assets/999").status_code == 404


def test_filters_and_search(client, server):
    client.post(
        "/assets",
        json={"hostname": "rtr-core-01", "ip_address": "10.0.0.1", "type": "router", "environment": "prod"},
    )
    client.post(
        "/assets",
        json={"hostname": "srv-dev-01", "ip_address": "10.0.2.10", "type": "server", "environment": "dev"},
    )
    assert len(client.get("/assets", params={"type": "server"}).json()) == 2
    assert len(client.get("/assets", params={"environment": "dev"}).json()) == 1
    assert [a["hostname"] for a in client.get("/assets", params={"q": "rtr"}).json()] == ["rtr-core-01"]


def test_update_status(client, server):
    r = client.patch(f"/assets/{server['id']}", json={"status": "maintenance"})
    assert r.status_code == 200
    assert r.json()["status"] == "maintenance"
    assert len(client.get("/assets", params={"status": "maintenance"}).json()) == 1


def test_delete(client, server):
    assert client.delete(f"/assets/{server['id']}").status_code == 204
    assert client.get(f"/assets/{server['id']}").status_code == 404


def test_stats(client, server):
    client.post(
        "/assets",
        json={"hostname": "vm-app-01", "ip_address": "10.0.3.5", "type": "vm", "environment": "preprod"},
    )
    s = client.get("/stats").json()
    assert s["total"] == 2
    assert s["by_type"] == {"server": 1, "vm": 1}
    assert s["by_environment"]["preprod"] == 1


def test_export_csv(client, server):
    r = client.get("/assets/export.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    lines = r.text.strip().splitlines()
    assert lines[0].startswith("id,hostname,ip_address")
    assert "srv-web-01" in lines[1]
