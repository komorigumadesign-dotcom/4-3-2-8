"""schedules.py の内容を Windows タスクスケジューラに反映する。

使い方:
    python register_tasks.py            # 反映する
    python register_tasks.py --dry-run  # 反映せず、実行される PowerShell を表示する
"""
import base64
import os
import re
import subprocess
import sys

from schedules import SCHEDULES

PREFIX = "DiscordNotify-"
DAY_NAMES = {
    "MON": "Monday", "TUE": "Tuesday", "WED": "Wednesday", "THU": "Thursday",
    "FRI": "Friday", "SAT": "Saturday", "SUN": "Sunday",
}


def validate(schedules):
    if not schedules:
        raise ValueError("schedules.py の SCHEDULES が空です。")
    seen = set()
    for s in schedules:
        name = s.get("name", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(f"name は英数字・ハイフン・アンダースコアのみ: {name!r}")
        if name in seen:
            raise ValueError(f"name が重複しています: {name}")
        seen.add(name)
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s.get("time", "")):
            raise ValueError(f"{name}: time は 'HH:MM' (00:00-23:59) で指定してください: {s.get('time')!r}")
        days = s.get("days")
        if days != "daily" and not (
            isinstance(days, list) and days and all(d in DAY_NAMES for d in days)
        ):
            raise ValueError(f"{name}: days は 'daily' か {sorted(DAY_NAMES)} の一部のリスト: {days!r}")
        if not str(s.get("message", "")).strip():
            raise ValueError(f"{name}: message が空です。")


def _q(text):
    """PowerShell の単一引用符文字列にする。"""
    return "'" + str(text).replace("'", "''") + "'"


def build_script(schedules, python_exe, workdir):
    validate(schedules)
    lines = [
        "$ErrorActionPreference = 'Stop'",
        f"$py = {_q(python_exe)}",
        f"$wd = {_q(workdir)}",
        "$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries",
        "$keep = @()",
    ]
    for s in schedules:
        task = PREFIX + s["name"]
        if s["days"] == "daily":
            trigger = f"New-ScheduledTaskTrigger -Daily -At {_q(s['time'])}"
        else:
            days = ",".join(DAY_NAMES[d] for d in s["days"])
            trigger = f"New-ScheduledTaskTrigger -Weekly -DaysOfWeek {days} -At {_q(s['time'])}"
        lines += [
            f"$a = New-ScheduledTaskAction -Execute $py -Argument {_q('run_schedule.py ' + s['name'])} -WorkingDirectory $wd",
            f"$t = {trigger}",
            f"Register-ScheduledTask -TaskName {_q(task)} -Action $a -Trigger $t -Settings $set "
            f"-Description 'Discord scheduled notification (managed by register_tasks.py)' -Force | Out-Null",
            f"$keep += {_q(task)}",
        ]
    lines += [
        f"Get-ScheduledTask -TaskName '{PREFIX}*' | Where-Object {{ $keep -notcontains $_.TaskName }} | "
        "ForEach-Object { Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false; 'removed: ' + $_.TaskName }",
        f"Get-ScheduledTask -TaskName '{PREFIX}*' | Get-ScheduledTaskInfo | "
        "ForEach-Object { $_.TaskName + '  next: ' + $_.NextRunTime }",
    ]
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    workdir = os.path.dirname(os.path.abspath(__file__))
    try:
        script = build_script(SCHEDULES, sys.executable, workdir)
    except ValueError as e:
        print(f"設定エラー: {e}", file=sys.stderr)
        return 1

    if "--dry-run" in argv:
        print(script)
        return 0

    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        capture_output=True,
    )
    out = result.stdout.decode("utf-8", errors="replace").strip()
    err = result.stderr.decode("utf-8", errors="replace").strip()
    if out:
        print(out)
    if result.returncode != 0:
        print(f"タスクの登録に失敗しました: {err}", file=sys.stderr)
        return 1
    print("反映しました。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
