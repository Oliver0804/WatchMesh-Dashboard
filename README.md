# WatchMesh Dashboard

即時監控面板：透過 **Meshtastic** 接收 Galaxy Watch（sw_watch）的生理數據，在網頁上繪製心率圖表與 GPS 地圖。

改寫自 [RockSentinel](https://github.com/Oliver0804/RockSentinel) 的 dashboard —— 原本從 433 RF 串口讀 `$BHR` 封包，現在改為**接 Meshtastic 節點、解析 `WatchData` 頻道的手錶廣播數據**。

## 資料流

```
Galaxy Watch ─(BLE 廣播)─→ Meshtastic scanner 節點 (SwWatchScanModule)
                                  │  解碼後以文字轉發到 WatchData 加密頻道
                                  ▼
                            LoRa mesh 網路
                                  ▼
        接收節點 ─(USB serial)─→ WatchMesh Dashboard ─(WebSocket)─→ 瀏覽器
                                  └ 解析文字 → 心率圖 + 地圖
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

1. 一台燒錄了 `SwWatchScanModule` 的 Meshtastic 節點負責掃描手錶廣播（ESP32 或 nRF52）。
2. 一台透過 **USB** 接到 dashboard 主機的 Meshtastic 接收節點，且已設定 `WatchData` 頻道與相同 PSK
   （可用 [meshtastic-swwatch](https://github.com/Oliver0804/meshtastic-swwatch) 的 `deploy-watchdata.sh` 設定）。
   - scanner 節點與接收節點可以是**同一台**（直接 USB 接 scanner 即可）。

## 本機執行

```bash
pip install -r requirements.txt
python app.py --listen-port 8080
# 開啟 http://localhost:8080，在上方選擇 Meshtastic 節點串口後按「連線」
```

或開機自動連線指定串口（免用 UI）：

```bash
python app.py --port /dev/ttyACM0
```

## Docker 佈署

> ⚠️ USB 直通**僅限 Linux 主機**。macOS / Windows 的 Docker Desktop 無法把 USB 序列裝置帶進 VM，請改用本機執行。

```bash
# 指定接收節點的序列裝置（Linux 通常是 /dev/ttyACM0 或 /dev/ttyUSB0）
MESH_PORT=/dev/ttyACM0 docker compose up -d --build
```

開啟 `http://<主機 IP>:8080`。`WATCHMESH_PORT` 已由 compose 帶入，啟動即自動連線；仍可在網頁上切換串口。

停止：

```bash
docker compose down
```

## 功能

- **多手錶心率圖表** — Chart.js 折線圖，同時追蹤多支手錶
- **GPS 地圖追蹤** — Leaflet 暗色地圖，即時位置與移動軌跡
- **SpO₂ / 精度顯示** — 裝置卡片與資訊面板顯示血氧與定位精度
- **WebSocket 即時推送** — 延遲 < 1 秒
- **串口選擇器** — 網頁上選擇 Meshtastic 節點，免重啟切換
- **中英雙語**

## 技術架構

| 元件 | 技術 |
|------|------|
| 後端 | FastAPI + WebSocket |
| Meshtastic 連線 | `meshtastic` Python lib（SerialInterface + pubsub） |
| 前端地圖 | Leaflet.js（CARTO dark tiles） |
| 前端圖表 | Chart.js |
| 佈署 | Docker / docker compose |

## 檔案結構

```
WatchMesh-Dashboard/
├── app.py                # FastAPI 後端（Meshtastic 接收 + WebSocket）
├── static/index.html     # 前端 SPA（地圖 + 圖表 + 節點選擇）
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```
