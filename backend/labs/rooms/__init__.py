"""Rooms: professor-hosted competitions (plus duel and exam in later pieces).

backend/core/registry.py imports every module or package in backend/labs/ and registers
its `blueprint`, so exposing it here is all that is needed.
"""
from . import assignments  # noqa: F401  (registers the /assignments endpoints)
from .routes import blueprint  # noqa: F401
