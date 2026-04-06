"""Build public URLs for files under MEDIA_ROOT."""

import re
from urllib.parse import unquote, urlparse

from django.conf import settings


def normalize_media_relative_path(stored: str) -> str:
    """
    Path under MEDIA_ROOT (no leading slash), e.g. uploads/processed/foo.jpg.

    Accepts basenames, relative paths, full http(s) URLs, or malformed values like
    uploads/processed/http://host/media/... (double-prefixed).
    """
    if not stored:
        return ""
    p = stored.strip()

    # Malformed: relative prefix glued before a full URL
    if "http://" in p or "https://" in p:
        m = re.search(r"https?://[^\s]+", p)
        if m:
            p = m.group(0)

    if p.startswith(("http://", "https://")):
        path = unquote(urlparse(p).path or "")
        path = path.lstrip("/")
        if path.startswith("media/"):
            path = path[len("media/") :]
        return path

    p = p.lstrip("/")
    if "/" in p:
        return p
    return f"uploads/processed/{p}"


def build_media_absolute_url(request, stored: str) -> str:
    """
    Absolute http(s) URL for a file under MEDIA_ROOT.
    `stored` may be a basename, uploads/... path, or a full URL (rebuilt for current host).
    """
    if not stored or request is None:
        return stored or ""
    rel = normalize_media_relative_path(stored)
    if not rel:
        return ""
    prefix = settings.MEDIA_URL.rstrip("/") + "/"
    return request.build_absolute_uri(prefix + rel)
