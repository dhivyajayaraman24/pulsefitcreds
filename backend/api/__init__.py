"""PulseFitCreds API package."""

from typing import Any

__all__ = ["app"]


def __getattr__(name: str) -> Any:
    """Load the FastAPI app lazily for package-level compatibility."""

    if name == "app":
        from api.main import app

        return app
    raise AttributeError(name)
