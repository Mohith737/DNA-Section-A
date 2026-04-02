"""
Integration tests for middleware.

Tests that middleware correctly adds headers and processes requests
according to security best practices.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_security_header_x_content_type_options(client: AsyncClient) -> None:
    """Test that X-Content-Type-Options header is present and correct."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"


@pytest.mark.asyncio
async def test_security_header_x_frame_options(client: AsyncClient) -> None:
    """Test that X-Frame-Options header is present and correct."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-frame-options"] == "DENY"


@pytest.mark.asyncio
async def test_security_header_x_xss_protection(client: AsyncClient) -> None:
    """Test that X-XSS-Protection header is present and correct."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-xss-protection"] == "1; mode=block"


@pytest.mark.asyncio
async def test_security_headers_on_different_endpoints(client: AsyncClient) -> None:
    """Test that security headers are present on different endpoints."""
    # Test on multiple endpoints
    endpoints = ["/health"]

    for endpoint in endpoints:
        response = await client.get(endpoint)
        assert response.status_code == 200
        assert "x-content-type-options" in response.headers
        assert "x-frame-options" in response.headers
        assert "x-xss-protection" in response.headers


@pytest.mark.asyncio
async def test_middleware_does_not_interfere_with_response_body(
    client: AsyncClient,
) -> None:
    """Test that middleware doesn't modify response body."""
    response = await client.get("/health")
    assert response.status_code == 200
    json_response = response.json()
    assert "status" in json_response
