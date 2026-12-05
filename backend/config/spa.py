"""Serve the Vite SPA index for non-API routes."""
from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, HttpResponse


def spa_index(_request: HttpRequest) -> HttpResponse:
    index = Path(settings.FRONTEND_DIST) / "index.html"
    if not index.is_file():
        raise Http404(
            "Frontend build missing. Run ./build.sh (or npm run build + copy to backend/frontend_dist)."
        )
    return FileResponse(index.open("rb"), content_type="text/html; charset=utf-8")
