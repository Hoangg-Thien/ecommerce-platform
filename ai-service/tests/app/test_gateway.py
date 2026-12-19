import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app.config import Settings
from app.main import create_app


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    def test_enabled_runtime_requires_gateway_token(self):
        with patch("app.config.os", SimpleNamespace(environ={"AI_CHAT_ENABLED": "true", "GROQ_API_KEY": "dummy"})):
            with self.assertRaisesRegex(ValueError, "AI_SERVICE_TOKEN"):
                Settings.from_env()

    async def test_gateway_and_read_only_callback(self):
        token = "x" * 32
        settings = Settings(chat_enabled=True, service_token=token, groq_api_key="dummy",
                            catalog_base_url="https://spring.invalid")
        calls = []

        def provider(request):
            calls.append("provider")
            self.assertNotIn("x-service-token", request.headers)
            call = dict(id="mock", type="function", function=dict(name="resolve_turn", arguments='{"intent":"categories"}'))
            return httpx.Response(200, json=dict(choices=[dict(finish_reason="tool_calls",
                                       message=dict(role="assistant", tool_calls=[call]))]))

        def catalog(request):
            calls.append("catalog")
            self.assertEqual(request.method, "GET")
            self.assertEqual(str(request.url), "https://spring.invalid/api/v1/categories")
            for header in ("cookie", "authorization", "x-service-token"):
                self.assertNotIn(header, request.headers)
            return httpx.Response(200, json=[dict(id=1, name="Demo")])

        app = create_app(settings, groq_transport=httpx.MockTransport(provider),
                         catalog_transport=httpx.MockTransport(catalog))
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://ai.invalid", trust_env=False
        ) as client:
            body = {"message": "Danh mục nào?"}
            self.assertEqual((await client.post("/ai/chat", json=body)).status_code, 401)
            probe = await client.post("/ai/chat", json={**body, "session_id": "a" * 43},
                                      headers={"X-Service-Token": token})
            self.assertEqual(probe.status_code, 410)
            self.assertEqual(calls, [])
            response = await client.post("/ai/chat", json=body, headers={"X-Service-Token": token})
            self.assertEqual(response.status_code, 200)
            self.assertIn("Demo", response.json()["reply"])
            self.assertEqual(calls, ["provider", "catalog"])
