"""Luca owns the HTTP interface under /api."""

from fastapi import APIRouter

router = APIRouter()

# TODO: Agree on the resource path with Ioana. Delegate to services.
# TODO: Add POST (201), list and single GET (200), PATCH or PUT (200)
# and DELETE (204). Map missing IDs to 404 and conflicts to 409.
