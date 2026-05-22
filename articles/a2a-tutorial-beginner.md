---
title: "【初心者向け】自分だけのAIチームを作ろう！A2A（Agent to Agent）連携の仕組みを体験するチュートリアル"
emoji: "🤝"
type: "tech"
topics: ["AI", "OpenAI", "Docker", "FastAPI", "Streamlit", "A2A"]
published: false
---

## この記事でできること

- **A2A（Agent to Agent）** とは何かを、会社組織の比喩で理解する
- Docker Compose で **3つのコンテナ**（UI・プランナー・リサーチャー）を起動する
- ブラウザ上で **AI 同士が JSON で会話する様子** をリアルタイムに観察する

サンプルコードは GitHub リポジトリにあります。

https://github.com/redwell/a2a/tree/main/a2a-tutorial-starter

:::message
**API キーは任意です。** `OPENAI_API_KEY` を設定しない場合、モック応答でチュートリアルを体験できます。
:::

## 1. はじめに：A2A（Agent to Agent）とは何か？

これまでの AI 活用では、**1つの巨大な AI** に「調べて、まとめて、文章にして」と全部お願いすることが多かったと思います。

A2A はその発想を変え、**役割の違う AI を複数用意し、お互いに仕事を渡し合う** やり方です。

### 会社組織に例えると

| 役割 | 本チュートリアルでの Agent | 仕事 |
|------|---------------------------|------|
| 窓口・統括 | **Local Agent（プランナー）** | ユーザーの要望を聞き、必要な調査を依頼し、最終プランを作る |
| 専門部署 | **Remote Agent（リサーチャー）** | 観光地・グルメなどの調査結果を返す |
| 社長 | **あなた（ユーザー）** | 「予算5万円で京都1泊2日」のように依頼する |

プランナーはリサーチャーに「この条件で調べて」と **決められた形式（JSON）** で依頼し、結果をもらってからプランを仕上げます。人間のチームワークと同じ構図です。

```mermaid
sequenceDiagram
    participant User as ユーザー
    participant UI as Streamlit_UI
    participant Local as Local_Agent
    participant Remote as Remote_Agent

    User->>UI: 旅行条件を入力
    UI->>Local: POST /chat
    Local->>Local: 依頼を解析
    Local->>Remote: POST /task（A2A JSON）
    Remote->>Remote: リサーチ実行
    Remote-->>Local: task_result
    Local->>Local: 旅程を生成
    UI->>Local: GET /logs（1秒ごと）
    UI->>Remote: GET /logs（1秒ごと）
    UI-->>User: 最終プラン表示
```

## 2. 今回体験する「未来」

起動後の UI は **3カラム** です。

- **左:** チャット（あなたの入力と最終回答）
- **中:** Local Agent の思考ログ
- **右:** Remote Agent の思考ログ

中央・右のカラムを見ると、「今、どちらの AI が何を考えているか」が分かります。ブラックボックスではなく、**連携の透明性** を体験するのがこのチュートリアルのねらいです。

```
┌─────────────┬──────────────────┬──────────────────┐
│   チャット   │  Local（プランナー） │ Remote（リサーチャー）│
│  入力/回答   │  思考ログ         │  思考ログ         │
└─────────────┴──────────────────┴──────────────────┘
```

スクリーンショットは `articles/images/` に配置する想定です（リポジトリの記事用フォルダを参照）。

## 3. たった2つの準備（環境構築）

複雑なセットアップは不要です。次の2つだけ用意してください。

1. **Docker Desktop** または **Podman**
2. **（任意）OpenAI API キー**

### リポジトリの取得と環境変数

```bash
git clone https://github.com/redwell/a2a.git
cd a2a/a2a-tutorial-starter
cp .env.example .env
```

`.env` の例:

```env
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o-mini
MOCK_LLM=false
```

API キーを空のままにすると、自動的に **モックモード** でサンプルの京都観光データが返ります。動作確認だけならこれで十分です。

:::message alert
本番運用では API キーや設定を各ファイルから直接読むのではなく、一元管理（環境変数・シークレット管理）することをおすすめします。チュートリアルでは分かりやすさのため `.env` + Docker Compose に限定しています。
:::

## 4. システムを起動してみよう

```bash
docker compose up -d --build
```

ブラウザで次を開きます。

http://localhost:8501

入力例:

> 予算5万円で京都1泊2日

「送信」を押すと、左に最終プラン、中央・右に各 Agent のログが流れます。

停止するとき:

```bash
docker compose down
```

## 5. A2Aの裏側解説：AIたちはどうやって会話しているのか？

ここからが本質です。AI 同士の連携は魔法ではなく、**ルールに基づいた HTTP + JSON のデータ通信** です。

### なぜログは「ポーリング」なのか？

各 Agent はメモリ上の配列に思考ログを溜め、UI が **1秒ごとに `GET /logs`** で取得します。ログファイルをコンテナ間で共有（ボリュームマウント）しないため、**Podman の rootless 環境** でも権限エラーが起きにくい設計です。

### A2A メッセージ（モックプロトコル）

Local → Remote（タスク依頼）:

```json
{
  "sender_id": "agent_local",
  "message_type": "task_request",
  "payload": {
    "task_id": "req-001",
    "description": "予算5万円での京都1泊2日旅行の観光地とグルメ情報をリストアップしてください。",
    "requirements": ["箇条書きであること", "URLを含めること"]
  }
}
```

Remote → Local（結果）:

```json
{
  "sender_id": "agent_remote",
  "message_type": "task_result",
  "payload": {
    "task_id": "req-001",
    "status": "success",
    "result_data": "1. 伏見稲荷大社...\n2. 湯豆腐...\n"
  }
}
```

型は Pydantic で検証しています（`a2a_protocol.py`）。

### Remote Agent の要点

`POST /task` で `task_request` を受け取り、リサーチ後に `task_result` を返します。

```python
@app.post("/task", response_model=A2ATaskResult)
def handle_task(request: A2ATaskRequest) -> A2ATaskResult:
    _append_log(f"**Local AgentからのA2Aタスクを受信:** {description[:80]}...")
    result_data = _research(description)
    _append_log("**タスク完了、結果を返信**")
    return A2ATaskResult(...)
```

### Local Agent の要点

`POST /chat` は **202 Accepted** で即応答し、バックグラウンドで Remote に依頼します。

```python
@app.post("/chat", status_code=202)
def chat(body: ChatRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(_process_chat, body.message)
    return ChatResponse(status="accepted", detail="処理を開始しました。")
```

`_process_chat` の流れ:

1. ユーザー依頼をログに記録
2. LLM でリサーチ項目を抽出（モック時は定型文）
3. `http://remote-agent:8002/task` に A2A JSON を POST
4. 返却データから旅行プランを生成

### UI の要点

`streamlit-autorefresh` で 1 秒ごとに再描画し、両 Agent の `/logs` を取得します。

```python
st_autorefresh(interval=1000, key="log_poll")
logs = requests.get(f"{LOCAL_AGENT_URL}/logs", timeout=5).json().get("logs", [])
```

## 6. 改造してみよう（次のステップ）

### 口調を変える

`agent_local/main.py` の `system` プロンプトを編集します。

```python
"content": "あなたは関西弁の旅行プランナーAIです。..."
```

### リサーチャーを「翻訳家」にする

`agent_remote/main.py` の `_research` 内プロンプトを、例えば次のように変更します。

```python
"content": "あなたは翻訳家AIです。入力文を自然な英語に翻訳してください。"
```

Local 側の `task_description` 生成プロンプトも「翻訳タスク」に合わせると、一貫したデモになります。

## 7. まとめ

今回は **localhost 上の 3 コンテナ** で A2A 風の連携を体験しました。

- **プランナー** がオーケストレーション
- **リサーチャー** が専門タスクを実行
- **JSON** で役割と結果をやり取り
- **ログ API + ポーリング** で可視化

本番の A2A では、この Remote Agent が **インターネット上の別サービス** になります。公式プロトコル（Linux Foundation 準拠）では JSON-RPC 2.0、SSE ストリーミング、Agent Card による能力宣伝などが加わり、動的にエージェントを組み合わせられるようになります（続編の構想はリポジトリの [Issue #6](https://github.com/redwell/a2a/issues/6) を参照）。

## トラブルシューティング

### OpenAI API エラー（認証・Rate Limit）

- `.env` の `OPENAI_API_KEY` を確認
- [利用状況ダッシュボード](https://platform.openai.com/usage) を確認
- とりあえず動かす: `MOCK_LLM=true`

### Docker が起動しない / ポート競合

`docker-compose.yml` のポートを変更します。

```yaml
ports:
  - "8502:8501"  # web-ui
  - "8011:8001"  # local-agent
  - "8012:8002"  # remote-agent
```

### Podman で権限エラー

本スターターはログ用マウントを使いません。追加マウント時は SELinux の `:Z` オプションなどを検討してください。

---

## 参考リンク

- リポジトリ: https://github.com/redwell/a2a
- 設計書: `A2Aチュートリアル設計書.md`
