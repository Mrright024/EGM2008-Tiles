from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.models import (
    BoundsModel,
    ErrorResponse,
    HealthResponse,
    ProvinceListResponse,
    ProvinceModel,
)
from app.services.tile_service import TileService, TileServiceError, UnknownProvinceError


settings = get_settings()
tile_service = TileService(settings)
frontend_dir = Path(__file__).resolve().parents[1] / "frontend"


def _build_cors_origins(cors_allow_origins: str) -> list[str]:
    origins = [origin.strip() for origin in cors_allow_origins.split(",") if origin.strip()]
    return origins or ["*"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.startup_error = None
    try:
        tile_service.ensure_ready()
    except TileServiceError as exc:
        app.state.startup_error = str(exc)
    yield


app = FastAPI(
    title="EGM2008 Province Tile Backend",
    version=settings.app_version,
    description=(
        "Download EGM2008 province-level clipped PGM files. "
        "The backend auto-downloads egm2008-1 and pre-crops China region."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_build_cors_origins(settings.cors_allow_origins),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


def get_tile_service() -> TileService:
    return tile_service


def get_startup_error(request: Request) -> str | None:
    return getattr(request.app.state, "startup_error", None)


def require_ready(startup_error: str | None = Depends(get_startup_error)) -> None:
    if startup_error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service startup preparation failed: {startup_error}",
        )


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/ui")


@app.get("/ui", include_in_schema=False)
def ui() -> FileResponse:
    return FileResponse(frontend_dir / "index.html")


@app.get("/health", response_model=HealthResponse)
def health(request: Request, config: Settings = Depends(get_settings)) -> HealthResponse:
    startup_error = get_startup_error(request)
    return HealthResponse(
        status="ok" if startup_error is None else "degraded",
        app_name=config.app_name,
        app_version=config.app_version,
        model=config.geoid_model,
        source_model_ready=config.source_model_path.exists(),
        china_tile_ready=config.china_tile_path.exists(),
        startup_error=startup_error,
    )


@app.get(
    "/api/v1/provinces",
    response_model=ProvinceListResponse,
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "Service not ready.",
        },
    },
)
def list_provinces(
    _: None = Depends(require_ready),
    service: TileService = Depends(get_tile_service),
    config: Settings = Depends(get_settings),
) -> ProvinceListResponse:
    provinces = []
    for province in service.list_provinces():
        provinces.append(
            ProvinceModel(
                code=province.code,
                name=province.name,
                suffix=province.suffix,
                bounds=BoundsModel(
                    lat_min=province.bounds.lat_min,
                    lat_max=province.bounds.lat_max,
                    lon_min=province.bounds.lon_min,
                    lon_max=province.bounds.lon_max,
                ),
                tile_ready=service.province_tile_path(province).exists(),
            ),
        )

    return ProvinceListResponse(
        model=config.geoid_model,
        china_tile_ready=config.china_tile_path.exists(),
        provinces=provinces,
    )


@app.get(
    "/api/v1/tiles/china/download",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "Service not ready.",
        },
    },
)
def download_china_tile(
    _: None = Depends(require_ready),
    config: Settings = Depends(get_settings),
) -> FileResponse:
    if not config.china_tile_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="China tile file does not exist.",
        )

    filename = f"{config.geoid_model}-{config.china_tile_suffix}.pgm"
    return FileResponse(
        path=config.china_tile_path,
        media_type="application/octet-stream",
        filename=filename,
    )


@app.get(
    "/api/v1/tiles/provinces/{province_code}/download",
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Province code not found.",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "Service not ready.",
        },
    },
)
def download_province_tile(
    province_code: str,
    _: None = Depends(require_ready),
    service: TileService = Depends(get_tile_service),
    config: Settings = Depends(get_settings),
) -> FileResponse:
    try:
        province, tile_path = service.get_or_create_province_tile(province_code)
    except UnknownProvinceError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TileServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    filename = f"{config.geoid_model}-{province.suffix}.pgm"
    return FileResponse(
        path=tile_path,
        media_type="application/octet-stream",
        filename=filename,
    )
