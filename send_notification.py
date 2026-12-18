"""Discord Webhook でチャンネルへ通知を1回送信するスクリプト。

使い方:
    python send_notification.py "通知したいメッセージ"
    echo "メッセージ" | python send_notification.py
"""
import os
import sys
import time

import requests
from dotenv import load_dotenv

MAX_LENGTH = 2000
MAX_RETRIES = 3
TIMEOUT = 10


class DiscordError(Exception):
    pass


def _split(content, limit=MAX_LENGTH):
    return [content[i:i + limit] for i in range(0, len(content), limit)] or [""]


def _post_chunk(webhook_url, chunk):
    for _ in range(MAX_RETRIES):
        resp = requests.post(webhook_url, json={"content": chunk}, timeout=TIMEOUT)
        status = resp.status_code
        if status in (200, 204):
            return
        if status == 429:
            time.sleep(float(resp.json().get("retry_after", 1)))
            continue
        if status in (401, 404):
            raise DiscordError(f"{status}: Webhook URL が無効か、削除されています。"
                               "DISCORD_WEBHOOK_URL を確認してください。")
        raise DiscordError(f"{status}: 送信に失敗しました: {resp.text}")
    raise DiscordError(f"レート制限により {MAX_RETRIES} 回リトライしても送信できませんでした。")


def send_message(webhook_url, content):
    """2000文字を超える場合は分割して送信する。"""
    for chunk in _split(content):
        _post_chunk(webhook_url, chunk)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    load_dotenv()
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        print("環境変数が未設定です: DISCORD_WEBHOOK_URL (.env を確認してください)", file=sys.stderr)
        return 1

    if not argv and sys.stdin.isatty():
        print('メッセージを指定してください。例: python send_notification.py "テスト通知"', file=sys.stderr)
        return 1

    content = " ".join(argv) if argv else sys.stdin.read().strip()
    if not content:
        print("送信するメッセージがありません。", file=sys.stderr)
        return 1

    try:
        send_message(webhook_url, content)
    except (DiscordError, requests.RequestException) as e:
        # requests の例外メッセージには Webhook URL(秘密情報)が含まれうるため、種類だけ表示する
        msg = e if isinstance(e, DiscordError) else type(e).__name__
        print(f"エラー: {msg}", file=sys.stderr)
        return 1
    print("送信しました。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
