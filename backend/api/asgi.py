"""ASGI entry point: ``uvicorn api.asgi:app``. Kept separate so importing the
factory in tests never reads the environment or opens a database."""

from .main import create_app

app = create_app()
