import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, health, submissions, voice
from app.core.config import get_settings
from app.core.errors import error_response, register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Multilingual Voice Form Filler", version="1.0.0")

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        # Reject oversized requests before the multipart body is read.
        if request.method == "POST":
            length = request.headers.get("content-length")
            if length is None or not length.isdigit():
                return error_response(411, "length_required", "Content-Length is required.")
            if int(length) > settings.max_audio_bytes + 64 * 1024:
                return error_response(413, "request_too_large", "The request is too large.")
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
    )
    register_error_handlers(app)
    for module in (health, auth, voice, submissions):
        app.include_router(module.router)
    return app


app = create_app()
