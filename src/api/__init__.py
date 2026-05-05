"""FastAPI API module for EMR Discrepancy Attributor."""

from fastapi import APIRouter

# Import routes for mounting
from .routes import router

__all__ = ["router"]