from typing import Any

import httpx
from fastapi import HTTPException, status

from .config import get_settings


async def request_internal(method: str, url: str, **kwargs: Any) -> Any:
    headers = kwargs.pop("headers", {})
    headers["X-Internal-Api-Key"] = get_settings().internal_api_key
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.request(method, url, headers=headers, **kwargs)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": "service_unavailable", "message": str(exc)},
        ) from exc

    if response.status_code >= 400:
        raise HTTPException(
            status_code=response.status_code,
            detail=response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
        )
    return response.json() if response.content else None

