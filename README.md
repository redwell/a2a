# A2A チュートリアル

AIエージェント同士の連携（A2A）を体験するチュートリアルプロジェクトです。

- 設計書: [A2Aチュートリアル設計書.md](A2Aチュートリアル設計書.md)
- サンプルコード: [a2a-tutorial-starter/](a2a-tutorial-starter/)
- Zenn 記事: [articles/a2a-tutorial-beginner.md](articles/a2a-tutorial-beginner.md)

## クイックスタート

```bash
cd a2a-tutorial-starter
cp .env.example .env
# OPENAI_API_KEY を設定（省略時はモック応答）
docker compose up -d --build
```

ブラウザで http://localhost:8501 を開いてください。

## 開発（テスト）

```bash
poetry install
poetry run pytest
```
