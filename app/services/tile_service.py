from __future__ import annotations

from pathlib import Path
import subprocess
import threading

from app.config import Settings
from app.provinces import Bounds, PROVINCES, PROVINCE_BY_CODE, ProvinceSpec
from app.services.pgm_geoid import PgmGeoidError, crop_pgm_by_bounds


class TileServiceError(RuntimeError):
    pass


class UnknownProvinceError(TileServiceError):
    pass


class TileService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._prepare_lock = threading.Lock()
        self._province_locks: dict[str, threading.Lock] = {}

    @property
    def source_model_path(self) -> Path:
        return self.settings.source_model_path

    @property
    def china_tile_path(self) -> Path:
        return self.settings.china_tile_path

    @property
    def province_tiles_dir(self) -> Path:
        return self.settings.tiles_dir / "provinces"

    def province_tile_path(self, province: ProvinceSpec) -> Path:
        filename = f"{self.settings.geoid_model}-{province.suffix}.pgm"
        return self.province_tiles_dir / filename

    def ensure_ready(self) -> None:
        with self._prepare_lock:
            self.settings.tiles_dir.mkdir(parents=True, exist_ok=True)
            self.province_tiles_dir.mkdir(parents=True, exist_ok=True)
            self._ensure_source_model()
            self._ensure_china_tile()

    def list_provinces(self) -> tuple[ProvinceSpec, ...]:
        return PROVINCES

    def get_or_create_province_tile(self, province_code: str) -> tuple[ProvinceSpec, Path]:
        normalized_code = province_code.strip().lower()
        province = PROVINCE_BY_CODE.get(normalized_code)
        if province is None:
            raise UnknownProvinceError(f"Unsupported province code: {province_code}")

        tile_path = self.province_tile_path(province)
        if tile_path.exists():
            return province, tile_path

        lock = self._province_locks.setdefault(province.code, threading.Lock())
        with lock:
            if tile_path.exists():
                return province, tile_path

            if not self.china_tile_path.exists():
                raise TileServiceError(
                    "China tile not found. Service is not prepared correctly.",
                )

            self._crop_file(
                source_path=self.china_tile_path,
                destination_path=tile_path,
                bounds=province.bounds,
                label=f"province={province.code}",
            )

        return province, tile_path

    def _ensure_source_model(self) -> None:
        if self.source_model_path.exists():
            return

        if not self.settings.geoid_download_enabled:
            raise TileServiceError(
                "Source model file is missing and auto download is disabled. "
                f"Expected file: {self.source_model_path}",
            )

        self.settings.geoid_data_parent_dir.mkdir(parents=True, exist_ok=True)
        command = [
            self.settings.geoid_download_bin,
            "-p",
            str(self.settings.geoid_data_parent_dir),
            self.settings.geoid_model,
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError as exc:
            raise TileServiceError(
                f"Cannot find download command: {self.settings.geoid_download_bin}",
            ) from exc

        if result.returncode != 0:
            stderr = result.stderr.strip()
            stdout = result.stdout.strip()
            message = stderr or stdout or "Unknown download error."
            raise TileServiceError(
                "Model download failed while running "
                f"`{' '.join(command)}`: {message}",
            )

        if not self.source_model_path.exists():
            raise TileServiceError(
                "Download command finished, but source model is still missing at "
                f"{self.source_model_path}.",
            )

    def _ensure_china_tile(self) -> None:
        if self.china_tile_path.exists():
            return

        china_bounds = Bounds(
            lat_min=self.settings.china_lat_min,
            lat_max=self.settings.china_lat_max,
            lon_min=self.settings.china_lon_min,
            lon_max=self.settings.china_lon_max,
        )
        self._crop_file(
            source_path=self.source_model_path,
            destination_path=self.china_tile_path,
            bounds=china_bounds,
            label="region=china",
        )

    def _crop_file(
        self,
        source_path: Path,
        destination_path: Path,
        bounds: Bounds,
        label: str,
    ) -> None:
        try:
            crop_pgm_by_bounds(
                source_path=source_path,
                destination_path=destination_path,
                bounds=bounds,
                description_suffix=label,
            )
        except PgmGeoidError as exc:
            raise TileServiceError(str(exc)) from exc
