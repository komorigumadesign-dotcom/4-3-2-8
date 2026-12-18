# Discord 通知スクリプト (Webhook)

Discord の Webhook を使って、指定チャンネルへメッセージを1回送信する Python スクリプトです。

## 準備
1. Discord で対象チャンネルの「チャンネルの編集」→「連携サービス」→「ウェブフック」を開きます。
2. 「新しいウェブフック」を作成し、「ウェブフックURLをコピー」します。
3. `.env.example` を `.env` にコピーし、`DISCORD_WEBHOOK_URL` にコピーした URL を記入します。
   Webhook URL を知っている人は誰でもそのチャンネルに投稿できます。`.env` は公開しないでください。

```
pip install -r requirements.txt
```

## 使い方
```
python send_notification.py "デプロイが完了しました"
echo "バックアップ完了" | python send_notification.py
```
2000文字を超える本文は自動で分割して送信します。失敗時は終了コード1で終了します。

## 定期配信(Windows)
配信の一覧は `schedules.py` に Python コードで書きます。

```python
SCHEDULES = [
    {"name": "daily", "time": "09:00", "days": "daily", "message": "定期通知です"},
    {"name": "weekday-report", "time": "18:00", "days": ["MON", "TUE", "WED", "THU", "FRI"], "message": "お疲れさまです"},
]
```

- 時刻・曜日の変更、配信の追加・削除をしたら、`python register_tasks.py` でタスクスケジューラに反映します。`--dry-run` を付けると、反映せず内容だけ確認できます。一覧から消した配信のタスクは削除されます。
- `message` だけの変更は、反映作業は不要です。実行時に `schedules.py` から読み込みます。
- 登録されるタスクの名前は `DiscordNotify-<name>` で、`python run_schedule.py <name>` を実行します。
- ログオン中のみ動きます。実行時刻に PC が起動していなければ、起動後に実行します。

cron を使う場合(Linux / macOS)は、`0 9 * * * cd /path/to/project && python send_notification.py "おはようございます"` のように登録します。

## テスト
```
python -m unittest -v
```
