# WatchMesh Dashboard

即時監控面板：瀏覽器（Chrome/Edge）透過 **Web Serial API** 直接以 USB 連上 **Meshtastic** 節點，解析 `WatchData` 頻道裡的 Galaxy Watch（sw_watch）生理數據，繪製心率圖表與 GPS 地圖。

**純前端、無後端** —— 整個 Meshtastic 協議解析都在瀏覽器裡用 [`@meshtastic/core`](https://www.npmjs.com/package/@meshtastic/core) 完成。改寫自 [RockSentinel](https://github.com/Oliver0804/RockSentinel) 的 dashboard（原本是 Python 後端讀 433 RF 串口）。

## 資料流

```
Galaxy Watch ─(BLE 廣播)─→ Meshtastic scanner 節點 (SwWatchScanModule)
                                  │ 解碼後以文字轉發到 WatchData 加密頻道
                                  ▼
                            LoRa mesh 網路
                                  ▼
        接收節點 ─(USB)─→ Chrome（Web Serial API）─→ WatchMesh Dashboard
                              └ @meshtastic/core 解析協議 → 文字 → 心率圖 + 地圖
```

韌體（`SwWatchScanModule`）轉發到 `WatchData` 頻道的文字格式：

```
03414b3898f70724 hr=74 spo2=0 24.986043,121.507318 ~20m
```

| 欄位 | 說明 |
|------|------|
| `03414b3898f70724` | 手錶裝置 ID（hex，取前 8 碼為顯示 ID） |
| `hr=74` | 心率 BPM（0 = 未量測） |
| `spo2=0` | 血氧 %（0 = 未量測） |
| `24.986043,121.507318` | 緯度,經度（WGS84） |
| `~20m` | GPS 精度（公尺） |

## 前置需求

1. 一台燒錄了 `SwWatchScanModule` 的 Meshtastic 節點掃描手錶廣播（ESP32 或 nRF52）。
2. 一台透過 **USB** 接到電腦的 Meshtastic 接收節點，且已設定 `WatchData` 頻道與相同 PSK
   （可用 [meshtastic-swwatch](https://github.com/Oliver0804/meshtastic-swwatch) 的 `deploy-watchdata.sh`）。
   - scanner 與接收節點可以是**同一台**（直接 USB 接 scanner 即可）。
3. **Chrome 或 Edge** 瀏覽器（Web Serial API；Firefox/Safari 不支援）。

## 使用

只是靜態網頁，用任何方式在 **localhost** 提供即可（Web Serial 需要安全內容環境）：

```bash
# 最簡單：任一靜態伺服器
cd static && python3 -m http.server 8080
# 開 http://localhost:8080 → 按「連線 USB」→ 在 Chrome 彈出的清單選你的節點
```

> ⚠️ Web Serial **只在安全內容環境**運作：`http://localhost` 或 HTTPS。用區網 IP 走純 HTTP（`http://192.168.x.x`）會讓連線鈕失效；遠端存取請加 TLS，或直接在插著電台的那台電腦開。

## Docker 佈署

```bash
docker compose up -d --build
# 開 http://localhost:8080
```

USB 由**你的瀏覽器**連，不是容器，所以 **不需要 `--device` 直通**，Linux / macOS / Windows 行為一致。容器只負責提供靜態檔（nginx）。

停止：`docker compose down`

## 功能

- **多手錶心率圖表** — Chart.js 折線圖，同時追蹤多支手錶
- **GPS 地圖追蹤** — Leaflet 暗色地圖，即時位置與移動軌跡
- **SpO₂ / 精度顯示** — 裝置卡片與資訊面板
- **Web Serial 直連** — Chrome 直接連 USB，無需安裝後端 / 驅動服務
- **中英雙語**

## 技術架構

| 元件 | 技術 |
|------|------|
| Meshtastic 連線 | `@meshtastic/core` + `@meshtastic/transport-web-serial`（Web Serial API） |
| 模組載入 | esbuild 預先打包成 `static/vendor/meshtastic.js`（browser target，無 runtime CDN） |
| 地圖 | Leaflet.js（CARTO dark tiles） |
| 圖表 | Chart.js |
| 佈署 | 靜態檔（nginx / 任何靜態伺服器） |

> 為什麼要自己打包？`@meshtastic/core` 的 logger 會用到 Node 內建（`os`/`path`/`util`/`process`/`Buffer`）。
> 直接用 esm.sh CDN 載入時，它的 Node polyfill 不完整（`util.types.isNativeError` 未實作），連線一觸即炸。
> 改用 esbuild 以 `--platform=browser` 打包並提供精簡 shim（見 `src/shims/`），即可在瀏覽器穩定運行。

## 開發 / 重新建置 bundle

只有改動相依套件或 shim 時才需要重建（產物 `static/vendor/meshtastic.js` 已 commit 進 repo）：

```bash
npm install
npm run build      # → static/vendor/meshtastic.js
```

## 檔案結構

```
WatchMesh-Dashboard/
├── static/
│   ├── index.html            # 整個 SPA（連線 + 解析 + 地圖 + 圖表）
│   └── vendor/meshtastic.js  # 預打包的 @meshtastic/core + transport（commit 進 repo）
├── src/
│   ├── meshtastic-entry.js   # 打包進入點
│   └── shims/                # os/path/util/process/Buffer 的 browser shim
├── build.mjs                 # esbuild 打包腳本
├── package.json
├── Dockerfile                # nginx 靜態服務
├── docker-compose.yml
└── README.md
```
