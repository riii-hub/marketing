# マーケティング分析・需要予測レポートアプリ (Python 3.12.10 / Render対応)

売上・アクセスデータの集計、口コミ・SNS感情分析、需要予測を行い、Webダッシュボード（HTML/PDF印刷）・Markdown・Excelでレポート出力するWebアプリケーションです。

## ローカル実行方法 (Python 3.12.10)
```bash
py -m pip install -r requirements.txt
py main.py
```
または:
```bash
py -m uvicorn main:app --reload
```
ブラウザで `http://127.0.0.1:8000` を開きます。

## Render へのデプロイ手順
1. このフォルダ一式を GitHub リポジトリにプッシュします。
2. Render ダッシュボードで **New +** -> **Web Service**（または **Blueprint**）を選択し、リポジトリを連携します。
3. 設定値:
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Environment Variables**: `PYTHON_VERSION` = `3.12.10`
