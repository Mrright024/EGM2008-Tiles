from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from platform import system

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if system() == "Windows":
    DEFAULT_GEOID_PARENT_DIR = Path("C:/ProgramData/GeographicLib")
else:
    DEFAULT_GEOID_PARENT_DIR = Path("/usr/local/share/GeographicLib")


class Settings(BaseSettings):
    app_name: str = Field(default="EGM2008 Province Tile Backend")
    app_version: str = Field(default="1.0.0")

    geoid_model: str = Field(
        default="egm2008-1",
        description="Source geoid model downloaded by geographiclib-get-geoids.",
    )
    geoid_data_parent_dir: Path = Field(
        default=DEFAULT_GEOID_PARENT_DIR,
        description="Parent directory passed to geographiclib-get-geoids -p.",
    )
    geoid_data_subdir: str = Field(
        default="geoids",
        description="Subdirectory under geoid_data_parent_dir storing *.pgm.",
    )
    geoid_download_bin: str = Field(
        default="geographiclib-get-geoids",
        description="Executable name or absolute path of geographiclib-get-geoids.",
    )
    geoid_download_enabled: bool = Field(
        default=True,
        description="Auto download model when source PGM is missing.",
    )

    tiles_dir: Path = Field(
        default=PROJECT_ROOT / "data" / "tiles",
        description="Directory storing pre-clipped China tile and province tiles.",
    )
    china_tile_suffix: str = Field(
        default="cn",
        description="Filename suffix for the pre-clipped China tile.",
    )

    china_lat_min: float = Field(default=17.0, ge=-90.0, le=90.0)
    china_lat_max: float = Field(default=54.5, ge=-90.0, le=90.0)
    china_lon_min: float = Field(default=72.0, ge=-180.0, le=180.0)
    china_lon_max: float = Field(default=136.0, ge=-180.0, le=180.0)

    cors_allow_origins: str = Field(
        default="*",
        description="Comma-separated CORS origins.",
    )

    model_config = SettingsConfigDict(
        env_prefix="EGMT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def geoid_data_dir(self) -> Path:
        return self.geoid_data_parent_dir / self.geoid_data_subdir

    @property
    def source_model_path(self) -> Path:
        return self.geoid_data_dir / f"{self.geoid_model}.pgm"

    @property
    def china_tile_path(self) -> Path:
        return self.tiles_dir / f"{self.geoid_model}-{self.china_tile_suffix}.pgm"


@lru_cache
def get_settings() -> Settings:
    return Settings()

