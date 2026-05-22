# A2A Tutorial Starter

「旅行代理店」シナリオで、Local Agent（プランナー）と Remote Agent（リサーチャー）が A2A 形式の JSON で連携するチュートリアル用サンプルです。

## 必要なもの

- Docker Desktop または Podman
- （任意）OpenAI API キー — 未設定時は **モック応答** で動作します

## 起動手順

```bash
cp .env.example .env
# .env に OPENAI_API_KEY を設定（省略可）

docker compose up -d --build
```

ブラウザで **http://localhost:8501** を開き、例えば次のように入力してください。

> 予算5万円で京都1泊2日

## 構成

| サービス | ポート | 役割 |
|----------|--------|------|
| web-ui | 8501 | Streamlit（3カラム UI） |
| local-agent | 8001 | プランナー（`/chat`, `/logs`） |
| remote-agent | 8002 | リサーチャー（`/task`, `/logs`） |

## ログの見方

UI は 1 秒ごとに各エージェントの `GET /logs` をポーリングします。ファイルのボリュームマウントは使わないため、Podman の rootless 環境でも権限問題が起きにくい設計です。

## 停止

```bash
docker compose down
```

## トラブルシューティング

### OpenAI API エラー（認証・Rate Limit）

- `.env` の `OPENAI_API_KEY` を確認してください
- [OpenAI の利用状況](https://platform.openai.com/usage) を確認してください
- 検証だけなら `MOCK_LLM=true` にすると API を使わずに動きます

### ポートが既に使われている

`docker-compose.yml` の `ports` を変更してください（例: `"8502:8501"`）。

### Podman / SELinux

本スターターはログ用のボリュームマウントを使いません。それでも起動に失敗する場合は、マウントを追加する際に `:Z` ラベルを付与するなど、環境固有の SELinux 設定を確認してください。

## 改造のヒント

- 口調・役割: `agent_local/main.py` と `agent_remote/main.py` のプロンプト文字列を編集
- A2A メッセージ形式: 各ディレクトリの `a2a_protocol.py`
