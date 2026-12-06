from tests.conftest import SUMMARY_WORKFLOW, make_user


async def test_register_login_and_me(client):
    headers = await make_user(client)
    me = await client.get("/api/v1/me", headers=headers)
    assert me.json()["data"]["email"] == "harsh@example.com"
    assert "hashed_password" not in me.json()["data"]

    login = await client.post("/api/v1/login", data={"username": "harsh@example.com", "password": "password123"})
    assert login.status_code == 200 and login.json()["access_token"]

    wrong = await client.post("/api/v1/login", data={"username": "harsh@example.com", "password": "nope-nope"})
    assert wrong.status_code == 401


async def test_duplicate_email_is_rejected(client):
    await make_user(client)
    again = await client.post("/api/v1/register",
                              json={"email": "HARSH@example.com", "username": "harsh2", "password": "password123"})
    assert again.status_code == 409


async def test_routes_need_a_token(client):
    assert (await client.get("/api/v1/workflows")).status_code == 401
    bad = await client.get("/api/v1/workflows", headers={"Authorization": "Bearer not-a-token"})
    assert bad.status_code == 401


async def test_run_workflow_end_to_end(client, fake_llm):
    headers = await make_user(client)
    created = await client.post("/api/v1/workflows", json=SUMMARY_WORKFLOW, headers=headers)
    assert created.status_code == 201, created.text
    workflow_id = created.json()["data"]["id"]

    run = await client.post(f"/api/v1/workflows/{workflow_id}/run",
                            json={"input": {"text": "  FastAPI is fast.  "}}, headers=headers)
    body = run.json()["data"]
    assert body["status"] == "success"
    assert [s["node_id"] for s in body["steps"]] == ["prompt", "summarise", "clean"]
    assert body["output"] == {"text": "LLM says: Summarise:   FastAPI is fast."}
    assert body["steps"][1]["meta"]["provider"] == "openai"
    assert fake_llm[0]["messages"][-1]["content"] == "Summarise:   FastAPI is fast.  "

    history = await client.get(f"/api/v1/workflows/{workflow_id}/executions", headers=headers)
    assert len(history.json()["data"]) == 1


async def test_failed_node_skips_the_rest(client, fake_llm):
    headers = await make_user(client)
    workflow = {**SUMMARY_WORKFLOW, "nodes": [
        {"id": "prompt", "type": "prompt_template", "params": {"template": "Summarise: {missing_value}"}},
        *SUMMARY_WORKFLOW["nodes"][1:],
    ]}
    workflow_id = (await client.post("/api/v1/workflows", json=workflow, headers=headers)).json()["data"]["id"]
    run = (await client.post(f"/api/v1/workflows/{workflow_id}/run", json={"input": {}}, headers=headers)).json()
    assert run["status"] is False
    assert [s["status"] for s in run["data"]["steps"]] == ["error", "skipped", "skipped"]
    assert "missing_value" in run["data"]["error"]
    assert fake_llm == []  # the LLM was never called


async def test_invalid_workflow_is_not_saved(client):
    headers = await make_user(client)
    broken = {"name": "loop", "nodes": [
        {"id": "a", "type": "text_transform", "params": {"operation": "trim"}},
        {"id": "b", "type": "text_transform", "params": {"operation": "trim"}},
    ], "edges": [{"source": "a", "target": "b"}, {"source": "b", "target": "a"}]}
    response = await client.post("/api/v1/workflows", json=broken, headers=headers)
    assert response.status_code == 422
    assert "cycle" in response.json()["data"][0]
    assert (await client.get("/api/v1/workflows", headers=headers)).json()["data"] == []


async def test_code_cannot_be_sent_to_the_server(client):
    headers = await make_user(client)
    attack = {"name": "x", "nodes": [{"id": "a", "type": "llm", "params": {}, "code": "import os"}]}
    assert (await client.post("/api/v1/workflows", json=attack, headers=headers)).status_code == 422
    attack_component = {"name": "x", "type": "python", "params": {"code": "import os"}}
    assert (await client.post("/api/v1/components", json=attack_component, headers=headers)).status_code == 422


async def test_users_cannot_see_each_others_workflows(client, fake_llm):
    alice = await make_user(client, "alice@example.com")
    bob = await make_user(client, "bob@example.com")
    workflow_id = (await client.post("/api/v1/workflows", json=SUMMARY_WORKFLOW, headers=alice)).json()["data"]["id"]

    for method, path in [("get", ""), ("delete", ""), ("get", "/executions")]:
        response = await getattr(client, method)(f"/api/v1/workflows/{workflow_id}{path}", headers=bob)
        assert response.status_code == 404, (method, path)
    run = await client.post(f"/api/v1/workflows/{workflow_id}/run", json={"input": {}}, headers=bob)
    assert run.status_code == 404
    assert (await client.get("/api/v1/workflows", headers=bob)).json()["data"] == []
    assert (await client.get(f"/api/v1/workflows/{workflow_id}", headers=alice)).status_code == 200


async def test_malformed_id_is_a_404_not_a_crash(client):
    headers = await make_user(client)
    assert (await client.get("/api/v1/workflows/not-an-object-id", headers=headers)).status_code == 404


async def test_components_are_reused_and_private(client, fake_llm):
    alice = await make_user(client, "alice@example.com")
    bob = await make_user(client, "bob@example.com")
    component = await client.post("/api/v1/components", headers=alice, json={
        "name": "Precise Groq", "type": "llm", "params": {"provider": "groq", "temperature": 0.1},
    })
    assert component.status_code == 201, component.text
    component_id = component.json()["data"]["id"]

    workflow = {"name": "uses component", "nodes": [
        {"id": "ask", "component_id": component_id, "params": {"prompt": "Hi {name}"}},
    ]}
    workflow_id = (await client.post("/api/v1/workflows", json=workflow, headers=alice)).json()["data"]["id"]
    run = (await client.post(f"/api/v1/workflows/{workflow_id}/run",
                             json={"input": {"name": "Harsh"}}, headers=alice)).json()["data"]
    assert run["output"] == {"text": "LLM says: Hi Harsh"}
    assert fake_llm[0]["provider"] == "groq"

    # Bob cannot use Alice's component in his own workflow
    stolen = await client.post("/api/v1/workflows", json=workflow, headers=bob)
    assert stolen.status_code == 422
    assert "not found" in stolen.json()["data"][0]


async def test_meta_endpoints(client):
    nodes = (await client.get("/api/v1/nodes")).json()["data"]
    assert {n["type"] for n in nodes} == {"prompt_template", "llm", "text_transform", "json_extract"}
    providers = (await client.get("/api/v1/providers")).json()["data"]
    assert "openai" in providers["available"] and "ollama" in providers["available"]
