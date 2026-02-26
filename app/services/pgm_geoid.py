from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from app.provinces import Bounds


EPSILON = 1e-9


class PgmGeoidError(RuntimeError):
    pass


@dataclass(frozen=True)
class GeoidPgmInfo:
    path: Path
    width: int
    height: int
    max_value: int
    data_offset: int
    offset: float
    scale: float
    description: str | None
    origin_lat: float
    origin_lon: float
    lat_step: float
    lon_step: float

    @property
    def bytes_per_row(self) -> int:
        return self.width * 2


@dataclass(frozen=True)
class CropResult:
    output_path: Path
    width: int
    height: int
    origin_lat: float
    origin_lon: float
    lat_step: float
    lon_step: float


def _parse_cardinal_value(token: str, positive: str, negative: str) -> float:
    value = token.strip()
    if not value:
        raise PgmGeoidError("Invalid empty cardinal token.")

    suffix = value[-1].upper()
    if suffix == positive.upper():
        return float(value[:-1])
    if suffix == negative.upper():
        return -float(value[:-1])
    return float(value)


def _format_cardinal_value(value: float, positive: str, negative: str) -> str:
    suffix = positive if value >= 0 else negative
    return f"{abs(value):.12f}{suffix}"


def _normalize_lon(lon: float, origin_lon: float) -> float:
    normalized = lon
    while normalized < origin_lon:
        normalized += 360.0
    while normalized >= origin_lon + 360.0:
        normalized -= 360.0
    return normalized


def _extract_comment_map(comments: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for raw in comments:
        line = raw.strip()
        if not line:
            continue
        parts = line.split(maxsplit=1)
        if len(parts) == 2 and parts[0] not in mapping:
            mapping[parts[0]] = parts[1].strip()
    return mapping


def read_pgm_info(path: Path) -> GeoidPgmInfo:
    with path.open("rb") as file_obj:
        magic = file_obj.readline().strip()
        if magic != b"P5":
            raise PgmGeoidError(f"{path} is not a binary P5 PGM file.")

        comments: list[str] = []
        tokens: list[str] = []
        while len(tokens) < 3:
            line = file_obj.readline()
            if not line:
                raise PgmGeoidError(f"{path} has an incomplete PGM header.")

            stripped = line.strip()
            if not stripped:
                continue

            if stripped.startswith(b"#"):
                comments.append(stripped[1:].decode("ascii", errors="replace"))
                continue

            line_no_inline_comment = line.split(b"#", maxsplit=1)[0]
            tokens.extend(
                token.decode("ascii", errors="strict")
                for token in line_no_inline_comment.split()
            )

        try:
            width = int(tokens[0])
            height = int(tokens[1])
            max_value = int(tokens[2])
        except ValueError as exc:
            raise PgmGeoidError(f"{path} contains non-numeric PGM dimensions.") from exc

        if width <= 0 or height <= 0:
            raise PgmGeoidError(f"{path} has invalid dimensions {width}x{height}.")
        if max_value != 65535:
            raise PgmGeoidError(
                f"{path} max value {max_value} is unsupported (expected 65535).",
            )

        data_offset = file_obj.tell()
        expected_data_bytes = width * height * 2
        file_size = path.stat().st_size
        if file_size - data_offset < expected_data_bytes:
            raise PgmGeoidError(
                f"{path} data section is too short: "
                f"need {expected_data_bytes} bytes, got {file_size - data_offset}.",
            )

    comment_map = _extract_comment_map(comments)

    try:
        offset = float(comment_map.get("Offset", "0.0"))
        scale = float(comment_map.get("Scale", "1.0"))
    except ValueError as exc:
        raise PgmGeoidError(f"{path} has invalid Offset/Scale comments.") from exc

    description = comment_map.get("Description")

    origin_text = comment_map.get("Origin")
    if origin_text:
        parts = origin_text.split()
        if len(parts) == 2:
            origin_lat = _parse_cardinal_value(parts[0], "N", "S")
            origin_lon = _parse_cardinal_value(parts[1], "E", "W")
        else:
            origin_lat = 90.0
            origin_lon = 0.0
    else:
        origin_lat = 90.0
        origin_lon = 0.0

    lat_step_text = comment_map.get("LatStep")
    lon_step_text = comment_map.get("LonStep")

    if lat_step_text is not None and lon_step_text is not None:
        try:
            lat_step = float(lat_step_text)
            lon_step = float(lon_step_text)
        except ValueError as exc:
            raise PgmGeoidError(f"{path} has invalid LatStep/LonStep comments.") from exc
    else:
        lat_step = -180.0 / (height - 1) if height > 1 else -180.0
        lon_step = 360.0 / width

    if abs(lat_step) < EPSILON or abs(lon_step) < EPSILON:
        raise PgmGeoidError(f"{path} has invalid grid spacing.")

    return GeoidPgmInfo(
        path=path,
        width=width,
        height=height,
        max_value=max_value,
        data_offset=data_offset,
        offset=offset,
        scale=scale,
        description=description,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        lat_step=lat_step,
        lon_step=lon_step,
    )


def _index_span_from_bounds(info: GeoidPgmInfo, bounds: Bounds) -> tuple[int, int, int, int]:
    lat_min = min(bounds.lat_min, bounds.lat_max)
    lat_max = max(bounds.lat_min, bounds.lat_max)
    lon_min = bounds.lon_min
    lon_max = bounds.lon_max
    if lon_min > lon_max:
        raise PgmGeoidError("Bounds crossing the dateline are not supported.")

    if info.width >= 21600:
        lon_min = _normalize_lon(lon_min, info.origin_lon)
        lon_max = _normalize_lon(lon_max, info.origin_lon)
        if lon_min > lon_max:
            raise PgmGeoidError("Normalized longitude range crosses dateline.")

    row_a = (lat_min - info.origin_lat) / info.lat_step
    row_b = (lat_max - info.origin_lat) / info.lat_step
    col_a = (lon_min - info.origin_lon) / info.lon_step
    col_b = (lon_max - info.origin_lon) / info.lon_step

    row_start = math.floor(min(row_a, row_b) + EPSILON)
    row_end = math.ceil(max(row_a, row_b) - EPSILON)
    col_start = math.floor(min(col_a, col_b) + EPSILON)
    col_end = math.ceil(max(col_a, col_b) - EPSILON)

    row_start = max(0, row_start)
    col_start = max(0, col_start)
    row_end = min(info.height - 1, row_end)
    col_end = min(info.width - 1, col_end)

    if row_start > row_end or col_start > col_end:
        raise PgmGeoidError("Bounds did not intersect the source grid.")

    return row_start, row_end, col_start, col_end


def crop_pgm_by_bounds(
    source_path: Path,
    destination_path: Path,
    bounds: Bounds,
    description_suffix: str,
) -> CropResult:
    info = read_pgm_info(source_path)
    row_start, row_end, col_start, col_end = _index_span_from_bounds(info, bounds)

    output_height = row_end - row_start + 1
    output_width = col_end - col_start + 1
    output_origin_lat = info.origin_lat + row_start * info.lat_step
    output_origin_lon = info.origin_lon + col_start * info.lon_step

    source_description = info.description or "EGM geoid model"
    output_description = f"{source_description}; {description_suffix}"

    destination_path.parent.mkdir(parents=True, exist_ok=True)

    with source_path.open("rb") as source_file, destination_path.open("wb") as dest_file:
        header = "\n".join(
            [
                "P5",
                "# Regional geoid tile generated by EGM2008-Tiles",
                f"# Description {output_description}",
                f"# SourceModel {source_path.name}",
                f"# Offset {info.offset:.12f}",
                f"# Scale {info.scale:.12f}",
                (
                    "# Origin "
                    f"{_format_cardinal_value(output_origin_lat, 'N', 'S')} "
                    f"{_format_cardinal_value(output_origin_lon, 'E', 'W')}"
                ),
                f"# LatStep {info.lat_step:.15f}",
                f"# LonStep {info.lon_step:.15f}",
                (
                    "# Bounds "
                    f"{min(bounds.lat_min, bounds.lat_max):.6f} "
                    f"{bounds.lon_min:.6f} "
                    f"{max(bounds.lat_min, bounds.lat_max):.6f} "
                    f"{bounds.lon_max:.6f}"
                ),
                f"{output_width} {output_height}",
                str(info.max_value),
                "",
            ],
        )
        dest_file.write(header.encode("ascii"))

        bytes_per_pixel = 2
        source_row_bytes = info.bytes_per_row
        output_row_bytes = output_width * bytes_per_pixel

        for row_index in range(row_start, row_end + 1):
            row_offset = info.data_offset + row_index * source_row_bytes
            pixel_offset = col_start * bytes_per_pixel
            source_file.seek(row_offset + pixel_offset)
            row_data = source_file.read(output_row_bytes)
            if len(row_data) != output_row_bytes:
                raise PgmGeoidError(
                    f"Failed to read full row {row_index} while cropping {source_path}.",
                )
            dest_file.write(row_data)

    return CropResult(
        output_path=destination_path,
        width=output_width,
        height=output_height,
        origin_lat=output_origin_lat,
        origin_lon=output_origin_lon,
        lat_step=info.lat_step,
        lon_step=info.lon_step,
    )

