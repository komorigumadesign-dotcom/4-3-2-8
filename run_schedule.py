"""schedules.py の配信を名前で指定して1回送信する(タスクスケジューラから呼ばれる)。

使い方: python run_schedule.py <name>
"""
import os
import sys

import requests
from dotenv import load_dotenv

import send_notification
from schedules import SCHEDULES


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("使い方: python run_schedule.py <name>", file=sys.stderr)
        return 1

    entry = next((s for s in SCHEDULES if s["name"] == argv[0]), None)
    if entry is None:
        names = ", ".join(s["name"] for s in SCHEDULES)
        print(f"配信 '{argv[0]}' は schedules.py にありません。登録済み: {names}", file=sys.stderr)
        return 1

    load_dotenv()
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        print("環境変数が未設定です: DISCORD_WEBHOOK_URL (.env を確認してください)", file=sys.stderr)
        return 1

    try:
        send_notification.send_message(webhook_url, entry["message"])
    except (send_notification.DiscordError, requests.RequestException) as e:
        msg = e if isinstance(e, send_notification.DiscordError) else type(e).__name__
        print(f"エラー: {msg}", file=sys.stderr)
        return 1
    print(f"送信しました: {entry['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
