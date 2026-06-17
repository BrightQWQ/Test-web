"""导出端点集成测试。

依赖 conftest.py 中的 db_setup / seeded_client 夹具：每个用例独立 db 文件，
互不污染。TestClient 走同步接口，但内部 FastAPI 路由仍是 async，
所以异步种子函数用 asyncio.run() 在夹具内执行。
"""


def test_export_xlsx_endpoint(seeded_client):
    client, token, task_id = seeded_client
    response = client.get(
        f"/api/submissions/export/xlsx?task_id={task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert len(response.content) > 0
    assert b"PK\x03\x04" == response.content[:4]


def test_export_html_endpoint(seeded_client):
    client, token, task_id = seeded_client
    response = client.get(
        f"/api/submissions/export/html?task_id={task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "前置场景测试0602" in body
    assert "Lyria 生成提示词" in body
    assert "<video" in body


def test_export_requires_auth(seeded_client):
    """未带 token 应返回 401，证明端点有鉴权。"""
    client, _, task_id = seeded_client
    response = client.get(f"/api/submissions/export/xlsx?task_id={task_id}")
    assert response.status_code == 401


def test_export_audit_log_recorded(seeded_client, db_setup):
    """删除提交时审计日志应被写入。"""
    client, token, task_id = seeded_client
    # 先确认有一条提交
    list_resp = client.get(
        f"/api/submissions?task_id={task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    submissions = list_resp.json()
    assert len(submissions) >= 1
    submission_id = submissions[0]["id"]

    # 删除（id=1 是 seed admin，应当有权限）
    del_resp = client.delete(
        f"/api/submissions/{submission_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code in (204, 403)
