"""定期配信の一覧。ここを編集して配信を追加・変更・削除する。

- name:    英数字・ハイフン・アンダースコアのみ。タスク名 DiscordNotify-<name> になる
- time:    "HH:MM" (24時間表記)
- days:    "daily"(毎日) または ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"] の一部
- message: 送信する文面

編集後の反映:
    - time / days / 配信の追加・削除:  python register_tasks.py  (確認だけなら --dry-run)
    - message だけの変更:               反映作業は不要(実行時に読み込まれる)
"""

SCHEDULES = [
    {"name": "daily", "time": "09:00", "days": "daily", "message": "定期通知です"},
    # {"name": "weekday-report", "time": "18:00", "days": ["MON", "TUE", "WED", "THU", "FRI"], "message": "今日もお疲れさまでした"},
]
