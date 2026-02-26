#!/usr/bin/env bash
set -euo pipefail

# Install GeographicLib from GitHub and download EGM2008 1' model.
# This mirrors the workflow used by Height-Translate-Backend.

GEOLIB_REF="${GEOLIB_REF:-v2.6}"
INSTALL_PREFIX="${INSTALL_PREFIX:-/usr/local}"
WORK_DIR="${WORK_DIR:-/tmp/geographiclib-build}"
DATA_PARENT_DIR="${DATA_PARENT_DIR:-${INSTALL_PREFIX}/share/GeographicLib}"

need_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

run_with_optional_sudo() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    need_cmd sudo
    sudo "$@"
  fi
}

need_cmd git
need_cmd cmake
need_cmd make

if command -v nproc >/dev/null 2>&1; then
  BUILD_JOBS="$(nproc)"
else
  BUILD_JOBS="2"
fi

echo "[1/4] Clone GeographicLib (${GEOLIB_REF})..."
rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}"
git clone --depth 1 --branch "${GEOLIB_REF}" \
  https://github.com/geographiclib/geographiclib.git \
  "${WORK_DIR}/src"

echo "[2/4] Build GeographicLib..."
cmake -S "${WORK_DIR}/src" -B "${WORK_DIR}/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="${INSTALL_PREFIX}"
cmake --build "${WORK_DIR}/build" --parallel "${BUILD_JOBS}"

echo "[3/4] Install GeographicLib..."
run_with_optional_sudo cmake --install "${WORK_DIR}/build"

if command -v geographiclib-get-geoids >/dev/null 2>&1; then
  GEOIDS_CMD="$(command -v geographiclib-get-geoids)"
elif [ -x "${INSTALL_PREFIX}/sbin/geographiclib-get-geoids" ]; then
  GEOIDS_CMD="${INSTALL_PREFIX}/sbin/geographiclib-get-geoids"
else
  echo "Cannot find geographiclib-get-geoids after installation." >&2
  exit 1
fi

echo "[4/4] Download egm2008-1 model..."
run_with_optional_sudo "${GEOIDS_CMD}" -p "${DATA_PARENT_DIR}" egm2008-1

echo "Done."
echo "Model path: ${DATA_PARENT_DIR}/geoids/egm2008-1.pgm"

