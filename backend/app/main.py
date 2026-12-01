"""FastAPI application entry point.

Run locally with:  uvicorn app.main:app --reload
  - "app.main" is this file, "app" is the FastAPI object below.
  - uvicorn is the server that listens on a port and hands HTTP requests to FastAPI.
  - --reload restarts the server automatically when I save a file.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings

# The title, description and version show up in the interactive docs at /docs.
app = FastAPI(
    title="Architect Inspire API",
    description="AI home architect: requirements, layouts, costs and drawings.",
    version="0.1.0",
)

# CORS (Cross-Origin Resource Sharing):
# Browsers block a page served from one origin (http://localhost:5173, the React app)
# from calling a different origin (http://localhost:8000, this API) unless the API
# explicitly says that origin is allowed. This middleware adds those "allowed" headers.
# I only allow the origins listed in settings instead of "*" so random sites can't
# call my API from a user's browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all endpoints defined in app/api/routes.py.
app.include_router(router)
