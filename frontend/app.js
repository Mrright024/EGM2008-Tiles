const healthStatusEl = document.getElementById("healthStatus");
const provinceSelectEl = document.getElementById("provinceSelect");
const boundsInfoEl = document.getElementById("boundsInfo");
const tipTextEl = document.getElementById("tipText");
const downloadBtnEl = document.getElementById("downloadBtn");
const downloadChinaBtnEl = document.getElementById("downloadChinaBtn");

let provinceCache = [];

function setTip(message) {
  tipTextEl.textContent = message || "";
}

function parseFilenameFromDisposition(headerValue) {
  if (!headerValue) return null;
  const match = /filename="?([^"]+)"?/i.exec(headerValue);
  return match ? match[1] : null;
}

async function triggerDownload(url, fallbackFilename) {
  const response = await fetch(url);
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body && body.detail) detail = body.detail;
    } catch (_) {
      // Ignore parse error and keep fallback detail.
    }
    throw new Error(detail);
  }

  const blob = await response.blob();
  const filename =
    parseFilenameFromDisposition(response.headers.get("content-disposition")) ||
    fallbackFilename;

  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);
}

function updateBoundsInfo() {
  const selectedCode = provinceSelectEl.value;
  const province = provinceCache.find((item) => item.code === selectedCode);
  if (!province) {
    boundsInfoEl.textContent = "经纬度范围：-";
    return;
  }
  const b = province.bounds;
  boundsInfoEl.textContent =
    `经纬度范围：lat ${b.lat_min} ~ ${b.lat_max}, lon ${b.lon_min} ~ ${b.lon_max}`;
}

async function loadHealth() {
  try {
    const response = await fetch("/health");
    const data = await response.json();
    if (data.status === "ok") {
      healthStatusEl.textContent = "正常";
      healthStatusEl.style.color = "#0f766e";
    } else {
      healthStatusEl.textContent = "降级";
      healthStatusEl.style.color = "#b45309";
      if (data.startup_error) setTip(`启动异常：${data.startup_error}`);
    }
  } catch (error) {
    healthStatusEl.textContent = "不可用";
    healthStatusEl.style.color = "#b91c1c";
    setTip(`无法获取健康状态：${error.message}`);
  }
}

async function loadProvinces() {
  provinceSelectEl.disabled = true;
  downloadBtnEl.disabled = true;
  downloadChinaBtnEl.disabled = true;
  setTip("正在加载省份列表...");

  try {
    const response = await fetch("/api/v1/provinces");
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `${response.status} ${response.statusText}`);
    }

    const data = await response.json();
    provinceCache = data.provinces || [];

    provinceSelectEl.innerHTML = "";
    for (const province of provinceCache) {
      const option = document.createElement("option");
      option.value = province.code;
      option.textContent = province.name;
      provinceSelectEl.appendChild(option);
    }

    const hasData = provinceCache.length > 0;
    provinceSelectEl.disabled = !hasData;
    downloadBtnEl.disabled = !hasData;
    downloadChinaBtnEl.disabled = !data.china_tile_ready;
    updateBoundsInfo();
    setTip(hasData ? "请选择省份并下载。" : "未获取到省份数据。");
  } catch (error) {
    provinceSelectEl.innerHTML = "<option>加载失败</option>";
    setTip(`加载省份失败：${error.message}`);
  }
}

provinceSelectEl.addEventListener("change", updateBoundsInfo);

downloadBtnEl.addEventListener("click", async () => {
  const code = provinceSelectEl.value;
  if (!code) {
    setTip("请先选择省份。");
    return;
  }

  const province = provinceCache.find((item) => item.code === code);
  const fallbackFilename = province
    ? `egm2008-1-${province.suffix}.pgm`
    : `egm2008-1-${code}.pgm`;

  downloadBtnEl.disabled = true;
  setTip("正在生成并下载省份模型...");
  try {
    await triggerDownload(`/api/v1/tiles/provinces/${encodeURIComponent(code)}/download`, fallbackFilename);
    setTip(`下载完成：${fallbackFilename}`);
  } catch (error) {
    setTip(`下载失败：${error.message}`);
  } finally {
    downloadBtnEl.disabled = false;
  }
});

downloadChinaBtnEl.addEventListener("click", async () => {
  downloadChinaBtnEl.disabled = true;
  setTip("正在下载中国裁切模型...");
  try {
    await triggerDownload("/api/v1/tiles/china/download", "egm2008-1-cn.pgm");
    setTip("下载完成：egm2008-1-cn.pgm");
  } catch (error) {
    setTip(`下载失败：${error.message}`);
  } finally {
    downloadChinaBtnEl.disabled = false;
  }
});

async function init() {
  await loadHealth();
  await loadProvinces();
}

void init();

