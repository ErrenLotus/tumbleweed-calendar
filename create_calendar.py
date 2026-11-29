
import csv
from datetime import datetime, timedelta
from pathlib import Path

# ファイル設定
CSV_FILE = "tumbleweed_events.csv"
ICS_FILE = "tumbleweed_events.ics"


def escape_ics(text):
    """ICS形式で特殊文字をエスケープする"""
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def create_calendar():

    csv_path = Path(CSV_FILE)

    if not csv_path.exists():
        print("CSVファイルが見つかりません:", CSV_FILE)
        return

    events = []

    # CSV読み込み
    with open(
        CSV_FILE,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        reader = csv.DictReader(f)

        for row in reader:

            # 成功した公演だけを対象にする
            if row["status"] != "成功":
                continue

            title = row["title"].strip()
            place = row["place"].strip()
            url = row["url"].strip()

            start = datetime.strptime(
                row["start"], "%Y-%m-%d"
            ).date()

            end = datetime.strptime(
                row["end"], "%Y-%m-%d"
            ).date()

            events.append({
                "title": title,
                "place": place,
                "url": url,
                "start": start,
                "end": end
            })

    # ICSファイルを作成
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Tumbleweed//Event Calendar//JA",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH"
    ]

    for event in events:

        start = event["start"]
        end = event["end"]

        # ICSの終了日は翌日を指定する
        exclusive_end = end + timedelta(days=1)

        title = escape_ics(event["title"])
        place = escape_ics(event["place"])
        url = event["url"]

        description = escape_ics(
            f"店舗：{event['place']}\n"
            f"公演ページ：{url}"
        )

        # URLを含めてイベントを作成
        uid = escape_ics(url) + "@tumbleweed.jp"

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{exclusive_end.strftime('%Y%m%d')}",
            f"SUMMARY:{title}",
            f"LOCATION:{place}",
            f"DESCRIPTION:{description}",
            f"URL:{url}",
            "END:VEVENT"
        ])

    lines.append("END:VCALENDAR")

    # ファイル保存
    with open(
        ICS_FILE,
        "w",
        encoding="utf-8",
        newline=""
    ) as f:

        f.write("\r\n".join(lines) + "\r\n")

    print("\n=== カレンダー作成完了 ===")
    print("登録対象:", len(events), "公演")
    print("保存先:", ICS_FILE)
    print("==========================")


if __name__ == "__main__":
    create_calendar()
