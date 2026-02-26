from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bounds:
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float


@dataclass(frozen=True)
class ProvinceSpec:
    code: str
    name: str
    suffix: str
    bounds: Bounds


PROVINCES: tuple[ProvinceSpec, ...] = (
    ProvinceSpec("beijing", "Beijing", "beijing", Bounds(39.4, 41.1, 115.4, 117.6)),
    ProvinceSpec("tianjin", "Tianjin", "tianjin", Bounds(38.5, 40.3, 116.7, 118.2)),
    ProvinceSpec("hebei", "Hebei", "hebei", Bounds(36.0, 42.7, 113.4, 119.9)),
    ProvinceSpec("shanxi", "Shanxi", "shanxi", Bounds(34.6, 40.8, 110.2, 114.6)),
    ProvinceSpec(
        "inner_mongolia",
        "Inner Mongolia",
        "inner-mongolia",
        Bounds(37.4, 53.6, 97.2, 126.1),
    ),
    ProvinceSpec("liaoning", "Liaoning", "liaoning", Bounds(38.7, 43.5, 118.8, 125.8)),
    ProvinceSpec("jilin", "Jilin", "jilin", Bounds(40.8, 46.3, 121.6, 131.3)),
    ProvinceSpec(
        "heilongjiang",
        "Heilongjiang",
        "heilongjiang",
        Bounds(43.4, 53.6, 121.2, 135.2),
    ),
    ProvinceSpec("shanghai", "Shanghai", "shanghai", Bounds(30.6, 31.9, 120.9, 122.2)),
    ProvinceSpec("jiangsu", "Jiangsu", "jiangsu", Bounds(30.7, 35.3, 116.3, 122.0)),
    ProvinceSpec("zhejiang", "Zhejiang", "zhejiang", Bounds(27.0, 31.2, 118.0, 123.0)),
    ProvinceSpec("anhui", "Anhui", "anhui", Bounds(29.4, 34.7, 114.9, 119.7)),
    ProvinceSpec("fujian", "Fujian", "fujian", Bounds(23.5, 28.4, 115.8, 120.7)),
    ProvinceSpec("jiangxi", "Jiangxi", "jiangxi", Bounds(24.5, 30.1, 113.6, 118.6)),
    ProvinceSpec("shandong", "Shandong", "shandong", Bounds(34.4, 38.5, 114.8, 122.7)),
    ProvinceSpec("henan", "Henan", "henan", Bounds(31.4, 36.4, 110.3, 116.7)),
    ProvinceSpec("hubei", "Hubei", "hubei", Bounds(29.0, 33.4, 108.3, 116.2)),
    ProvinceSpec("hunan", "Hunan", "hunan", Bounds(24.6, 30.1, 108.8, 114.3)),
    ProvinceSpec("guangdong", "Guangdong", "guangdong", Bounds(20.1, 25.6, 109.5, 117.3)),
    ProvinceSpec("guangxi", "Guangxi", "guangxi", Bounds(20.9, 26.5, 104.4, 112.1)),
    ProvinceSpec("hainan", "Hainan", "hainan", Bounds(18.0, 20.2, 108.5, 111.3)),
    ProvinceSpec("chongqing", "Chongqing", "chongqing", Bounds(28.2, 32.2, 105.2, 110.2)),
    ProvinceSpec("sichuan", "Sichuan", "sichuan", Bounds(26.0, 34.3, 97.3, 108.6)),
    ProvinceSpec("guizhou", "Guizhou", "guizhou", Bounds(24.6, 29.3, 103.6, 109.6)),
    ProvinceSpec("yunnan", "Yunnan", "yunnan", Bounds(21.1, 29.3, 97.5, 106.2)),
    ProvinceSpec("tibet", "Tibet", "tibet", Bounds(26.8, 36.5, 78.2, 99.2)),
    ProvinceSpec("shaanxi", "Shaanxi", "shaanxi", Bounds(31.7, 39.6, 105.5, 111.3)),
    ProvinceSpec("gansu", "Gansu", "gansu", Bounds(32.6, 42.9, 92.2, 108.8)),
    ProvinceSpec("qinghai", "Qinghai", "qinghai", Bounds(31.5, 39.2, 89.4, 103.1)),
    ProvinceSpec("ningxia", "Ningxia", "ningxia", Bounds(35.2, 39.4, 104.3, 107.7)),
    ProvinceSpec("xinjiang", "Xinjiang", "xinjiang", Bounds(34.3, 49.3, 73.4, 96.5)),
    ProvinceSpec("hong_kong", "Hong Kong", "hong-kong", Bounds(22.1, 22.6, 113.8, 114.5)),
    ProvinceSpec("macao", "Macao", "macao", Bounds(22.1, 22.3, 113.5, 113.7)),
    ProvinceSpec("taiwan", "Taiwan", "taiwan", Bounds(21.8, 25.4, 119.2, 122.1)),
)

PROVINCE_BY_CODE: dict[str, ProvinceSpec] = {province.code: province for province in PROVINCES}

