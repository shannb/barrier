"""FastAPI app factory."""
from typing import Annotated

from fastapi import Depends, FastAPI

from api.deps import get_caller
from api.identity import Caller


def create_app() -> FastAPI:
    app = FastAPI(title="Barrier")

    @app.get("/whoami")
    def whoami(caller: Annotated[Caller, Depends(get_caller)]) -> dict[str, object]:
        return {"sub": caller.sub, "groups": sorted(caller.groups)}

    return app


app = create_app()
