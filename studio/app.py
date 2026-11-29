"""Same-origin localhost application and restricted production operations."""

from contextlib import asynccontextmanager
from html import escape
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from curriculum_progress import record_milestone
from qa import captions
from reel import FPS, stamp
from studio.catalog import COLLECTIONS, Catalog
from studio.jobs import Jobs

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path(__file__).with_name("static")
STATIC_FILES = {"app.js", "studio.css", "icon.svg"}
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
        "media-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
MEDIA_TYPES = {"video": "video/mp4", "cover": "image/png", "subtitles": "text/plain"}
BAD_PACKAGE = "The requested asset or package is unavailable."


class Submit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["validate", "render"]
    episodes: list[str] = Field(min_length=1, max_length=15)


class Cancel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Milestone(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["reviewed", "approved", "published"]
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    note: str = Field(default="", max_length=1500)
    technical: str = Field(default="", max_length=1500)
    playback: str = Field(default="", max_length=1500)
    url: str | None = Field(default=None, max_length=1500)


def meaningful(note):
    return len(note.strip()) >= 20 and len(note.split()) >= 4


def create_app(root=ROOT, port=8765):
    catalog = Catalog(root)
    jobs = Jobs(catalog)
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    @asynccontextmanager
    async def lifespan(_):
        jobs.start()
        try:
            yield
        finally:
            jobs.close()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None,
                  redirect_slashes=False)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        hosts = request.headers.getlist("host")
        if len(hosts) != 1 or hosts[0] not in allowed_hosts:
            return JSONResponse({"detail": "Use the Studio localhost address."}, 400, headers=SECURITY_HEADERS)
        if request.method not in ("GET", "HEAD"):
            headers = request.headers
            if (headers.getlist("origin") != [f"http://{hosts[0]}"]
                    or headers.getlist("x-reelengine-intent") != ["studio"]
                    or headers.get("content-type", "").split(";")[0].strip() != "application/json"):
                return JSONResponse({"detail": "This action requires the same-origin Studio page."}, 403,
                                    headers=SECURITY_HEADERS)
            length = headers.get("content-length", "")
            if not length.isascii() or not length.isdecimal() or len(length) > 5 or int(length) > 12000:
                return JSONResponse({"detail": "Action payload is missing or too large."}, 413,
                                    headers=SECURITY_HEADERS)
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_, __):
        return JSONResponse({"detail": "Check the selected episodes and form values."}, status_code=422)

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html", media_type="text/html")

    @app.api_route("/studio-assets/{name}", methods=["GET", "HEAD"], include_in_schema=False)
    def static_file(name: str):
        if name in STATIC_FILES:
            return FileResponse(STATIC / name)
        if name in ("Inter.ttf", "JetBrainsMono.ttf"):
            return FileResponse(ROOT / "assets" / "fonts" / name, media_type="font/ttf")
        raise HTTPException(404)

    @app.get("/api/studio")
    def snapshot():
        try:
            return catalog.snapshot()
        except (OSError, ValueError, IndexError):
            raise HTTPException(503, "Studio could not read the local curriculum or configuration.") from None

    @app.get("/api/episode/{slug}")
    def episode(slug: str, collection: str | None = None):
        if collection is not None and collection not in COLLECTIONS:
            raise HTTPException(404, BAD_PACKAGE)
        try:
            return catalog.workspace(slug, collection)
        except (OSError, ValueError):
            raise HTTPException(404, BAD_PACKAGE) from None

    @app.api_route("/media/{collection}/{slug}/{asset}", methods=["GET", "HEAD"])
    def media(collection: str, slug: str, asset: str, download: bool = False):
        try:
            if not any(row["id"] == slug for row in catalog.roadmap()):
                raise ValueError("Unknown lesson")
            if asset == "track":
                spans = captions(catalog.asset(collection, slug, "subtitles"))
                cue_text = "\n\n".join(f"{stamp(round(start * FPS)).replace(',', '.')} --> "
                                       f"{stamp(round(end * FPS)).replace(',', '.')}\n{escape(text)}"
                                       for start, end, text in spans)
                return Response("WEBVTT\n\n" + cue_text.strip() + "\n", media_type="text/vtt")
            path = catalog.asset(collection, slug, asset)
        except (OSError, ValueError):
            raise HTTPException(404, BAD_PACKAGE) from None
        return FileResponse(path, media_type=MEDIA_TYPES[asset], filename=path.name if download else None)

    @app.get("/api/jobs")
    def job_list():
        return jobs.list()

    @app.post("/api/jobs", status_code=202)
    def queue_job(body: Submit):
        try:
            return jobs.submit(body.action, body.episodes)
        except (ValueError, OSError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else "Unable to read a selected production spec."
            raise HTTPException(409, message) from None

    @app.post("/api/jobs/{key}/cancel")
    def cancel_job(key: str, _: Cancel):
        try:
            jobs.cancel(key)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None
        return {"ok": True}

    @app.post("/api/review/{collection}/{slug}")
    def milestone(collection: str, slug: str, body: Milestone):
        try:
            row = next((row for row in catalog.roadmap() if row["id"] == slug), None)
            if row is None:
                raise ValueError("Unknown lesson")
            package = catalog.package(collection, slug)
            if not package["reviewable"]:
                raise ValueError("A verified production package or reviewed offline draft is required")
            if body.stage == "reviewed":
                if not meaningful(body.technical) or not meaningful(body.playback):
                    raise ValueError("Describe both the technical check and the playback check.")
                note = f"Technical review\n{body.technical.strip()}\n\nPlayback review\n{body.playback.strip()}"
            else:
                if not meaningful(body.note):
                    raise ValueError("Provide a specific note of at least four words and 20 characters.")
                note = body.note
            if body.url:
                url = urlsplit(body.url)
                if url.username or url.password or any(char.isspace() for char in body.url):
                    raise ValueError("Enter a public HTTPS URL without credentials.")
            record_milestone(row, catalog.package_path(collection, slug).parent,
                             body.stage, note, body.url, episode=catalog.episode(slug, collection),
                             expected_digest=body.digest)
        except OSError:
            raise HTTPException(409, "Studio could not read or save the package review.") from None
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None
        return {"ok": True}

    return app
