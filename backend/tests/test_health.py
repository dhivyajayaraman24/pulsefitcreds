"""Tests for the preview health endpoint."""

from unittest import TestCase

import pytest
from httpx import ASGITransport, AsyncClient

from api.main import app

assertions = TestCase()


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok() -> None:
    """Verify the API health response used by preview readiness.

    run_id=6553ce52864a4dde8dffe1cf4acd44cd task_id=TASK-001
    AC-001 verifies the API health response used by preview readiness.
    """

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        response = await client.get("/api/health")

    assertions.assertEqual(response.status_code, 200)
    assertions.assertEqual(response.json(), {"status": "ok"})
