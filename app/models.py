from pydantic import BaseModel, Field


class BoundsModel(BaseModel):
    lat_min: float = Field(description="South bound latitude in degrees.")
    lat_max: float = Field(description="North bound latitude in degrees.")
    lon_min: float = Field(description="West bound longitude in degrees.")
    lon_max: float = Field(description="East bound longitude in degrees.")


class ProvinceModel(BaseModel):
    code: str
    name: str
    suffix: str
    bounds: BoundsModel
    tile_ready: bool = Field(
        description="True when the province tile file already exists on disk.",
    )


class ProvinceListResponse(BaseModel):
    model: str
    china_tile_ready: bool
    provinces: list[ProvinceModel]


class HealthResponse(BaseModel):
    status: str
    app_name: str
    app_version: str
    model: str
    source_model_ready: bool
    china_tile_ready: bool
    startup_error: str | None = None


class ErrorResponse(BaseModel):
    detail: str

