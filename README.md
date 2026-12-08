# 元素碰碰樂 V1.0

以 Python Flask + HTML/CSS/JavaScript 製作的 3～4 人同機輪流制卡牌遊戲。前端使用 Three.js 製作輕量魔法能量背景；完整 3D 工坊、角色模型與進階演出保留給後續階段。

## 功能

- 3～4 位玩家，可自訂玩家名稱。
- 40 張牌：火、水、風、土各 9 張，碰碰炸彈 4 張。
- 每位玩家起手 3 張；起手抽到炸彈會放回牌堆、洗牌後重抽。
- 正常回合抽 1 張、棄 1 張；達成三張相同元素立即獲勝。
- 炸彈事件：炸彈放回牌堆洗牌，其他玩家搶拍桌；第一個按下拍桌按鈕者獲得炸彈人隨機交出的一張元素牌。
- 接收者先棄一張回到 3 張；炸彈人補抽一張回到 3 張。補牌若抽到炸彈，炸彈放回洗牌並重抽。
- 接收者再執行一次正常抽牌、棄牌；事件完成後，輪到炸彈人的下一位玩家。
- 牌堆用完時回收棄牌堆並重新洗牌；勝利與無牌可抽的結束狀態皆有處理。
- 遊戲紀錄、目前階段提示、重新開始與返回主選單。

## 規則依據與差異紀錄

期中報告簡報記載 40 張牌、四種元素各 9 張、炸彈 4 張；3～4 人；起手每人 3 張；一般回合抽一張、丟一張；抽到炸彈時全員拍桌，最慢者送牌給炸彈人。

後續專案修正內容與期中報告有差異，本版依照較新的確認內容實作：

1. 元素採火、水、風、土四種，不包含早期 Python 草稿中的「木」；牌組為 40 張（4×9 + 4）。
2. 炸彈事件改為最快拍桌者從炸彈人手中隨機取得一張元素牌，取代報告中的「最慢拍桌者送牌給炸彈人」。
3. 接收者先棄牌；炸彈人補牌；接收者再完成一次正常抽牌、棄牌。這是後續討論的流程版本。
4. 起手炸彈及炸彈補牌時遇到的炸彈，均放回牌堆洗牌重抽，不作為連鎖炸彈事件。

如需恢復期中報告原始規則，應先確認後再修改 `game/engine.py`，本版不混用兩套規則。

## 專案結構

```text
element-boom-v1/
├── app.py                 # Flask app 與 JSON API
├── game/
│   ├── __init__.py
│   └── engine.py          # 牌組、回合、炸彈、勝利判定
├── templates/index.html   # 遊戲介面
├── static/
│   ├── style.css
│   └── app.js             # API 串接、互動 UI、Three.js 輕量背景
├── tests/
│   ├── test_engine.py
│   └── test_api.py
├── original_files/        # 保留的來源簡報與原始 HTML
├── requirements.txt
├── README.md
└── PROGRESS.md
```

## 本機執行（Windows）

建議 Python 3.10 以上。Windows 會略過僅支援 Unix 的 gunicorn；本機使用 Flask 開發伺服器，Render（Linux）則會安裝 gunicorn。

```powershell
cd element-boom-v1
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

開啟 Chrome，進入：`http://127.0.0.1:5000`

Three.js 與 Google Fonts 使用 CDN；若 CDN 無法連線，遊戲規則與 API 仍可運作，Three.js 背景會退回 CSS 背景。

## 執行測試

```powershell
python -m unittest discover -s tests -v
```

## JSON API

- `GET /api/health`：服務健康檢查。
- `POST /api/new`：建立遊戲。JSON 例如 `{"player_count":3,"names":["玩家A","玩家B","玩家C"]}`。
- `GET /api/state/<game_id>`：取得遊戲狀態。
- `POST /api/action/<game_id>`：執行動作。`action` 支援 `draw`、`discard`、`slap`、`recipient_extra_draw`；棄牌需傳 `card_index`，拍桌需傳 `player_index`。

## Render 部署

1. 將專案推送至 GitHub。
2. 在 Render 建立 **Web Service** 並連接儲存庫。
3. Build Command：`pip install -r requirements.txt`
4. Start Command：`gunicorn app:app`
5. Runtime 選擇 Python。Render 會提供 `PORT`，Flask/Gunicorn 會使用平台指定連接埠。

V1.0 使用記憶體保存遊戲狀態，適合本機展示與單一服務執行個體。重新部署或服務重啟後，進行中的遊戲會消失；多執行個體與持久化儲存尚未實作。

## 階段界線

V1.0 只完成可玩的遊戲流程、API、介面及 Three.js 輕量背景。完整漂浮島嶼、圓形魔法桌、四區環境、精靈 3D 模型、卡牌 3D 動畫、事件鏡頭及進階音效均留待 V2.0～V4.0。
