
import requests
import csv
import re
import time

from bs4 import BeautifulSoup
from datetime import date
from urllib.parse import urljoin, urlparse

BASE_URL = "https://tumbleweed.jp/event/"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

# 取得対象から除外するページ
EXCLUDED_SLUGS = {
    "ongoing",
    "upcoming",
    "archive",
    "event",
    "panel-fighters",
    "h-magical-trial",
    "hirameki-exam-simokita",
    "hirameki-exam-xmas",
}


def get_event_links(session):

    print("=== 公演一覧を取得中 ===")

    response = session.get(
        BASE_URL,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    events = []
    seen = set()
    excluded = []

    for link in soup.find_all("a", href=True):

        url = urljoin(BASE_URL, link["href"])
        parsed = urlparse(url)

        if parsed.netloc != urlparse(BASE_URL).netloc:
            continue

        if not parsed.path.startswith("/event/"):
            continue

        slug = parsed.path.rstrip("/").split("/")[-1]

        if slug in EXCLUDED_SLUGS:
            excluded.append(slug)
            continue

        if not slug:
            continue

        if url in seen:
            continue

        seen.add(url)
        events.append(url)

    print("取得対象の公演数:", len(events))
    print("除外したページ数:", len(set(excluded)))

    return events


def extract_schedule(session, url):

    response = session.get(
        url,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    # 公演名
    title_tag = soup.find("h1")

    title = (
        title_tag.get_text(" ", strip=True)
        if title_tag else "公演名不明"
    )

    # 店舗名
    place = ""

    if title_tag:

        place_link = title_tag.find_next(
            "a",
            href=re.compile(r"^/place/")
        )

        if place_link:

            place = (
                place_link.get("title")
                or place_link.get_text(strip=True)
            )

    # SCHEDULEを探す
    heading = None

    for h3 in soup.find_all("h3"):

        if h3.get_text(strip=True).upper() == "SCHEDULE":
            heading = h3
            break

    if heading is None:
        raise ValueError("SCHEDULEが見つかりません")

    header_block = heading.parent

    schedule_block = header_block.find_next_sibling("div")

    if schedule_block is None:
        raise ValueError("日程ブロックが見つかりません")

    # 日付を取得
    spans = schedule_block.find_all("span")

    tokens = [
        span.get_text(strip=True)
        for span in spans
    ]

    dates = []
    current_year = None

    for token in tokens:

        year_match = re.fullmatch(
            r"(\d{4})\.",
            token
        )

        if year_match:
            current_year = int(year_match.group(1))
            continue

        date_match = re.fullmatch(
            r"(\d{1,2})\.(\d{1,2})",
            token
        )

        if date_match and current_year:

            month = int(date_match.group(1))
            day = int(date_match.group(2))

            dates.append(
                date(current_year, month, day)
            )

    if len(dates) < 2:
        raise ValueError(
            f"日付を2つ取得できません: {tokens}"
        )

    # 店舗名の取得確認
    if not place:
        return {
            "title": title,
            "place": "",
            "start": dates[0],
            "end": dates[1],
            "url": url,
            "status": "要確認",
            "error": "店舗名が見つかりません"
        }

    return {
        "title": title,
        "place": place,
        "start": dates[0],
        "end": dates[1],
        "url": url,
        "status": "成功",
        "error": ""
    }


def main():

    results = []

    with requests.Session() as session:

        session.headers.update(HEADERS)

        # 全公演のURLを取得
        urls = get_event_links(session)

        print("\n=== 全公演の取得開始 ===")

        for i, url in enumerate(urls, start=1):

            print(
                f"\n[{i}/{len(urls)}] 取得中..."
            )

            try:

                result = extract_schedule(
                    session,
                    url
                )

                results.append(result)

                print("公演名:", result["title"])
                print("店舗名:", result["place"])
                print("開始日:", result["start"])
                print("終了日:", result["end"])
                print("結果:", result["status"])

                if result["error"]:
                    print("確認内容:", result["error"])

            except Exception as e:

                results.append({
                    "title": "",
                    "place": "",
                    "start": "",
                    "end": "",
                    "url": url,
                    "status": "要確認",
                    "error": str(e)
                })

                print("取得失敗:", e)

            # サーバーへの負荷を軽減
            time.sleep(0.5)

    # CSVに保存
    filename = "tumbleweed_events.csv"

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "title",
                "place",
                "start",
                "end",
                "url",
                "status",
                "error"
            ]
        )

        writer.writeheader()

        for result in results:
            writer.writerow(result)

    # 結果の集計
    success = sum(
        1 for r in results
        if r["status"] == "成功"
    )

    failed = len(results) - success

    print("\n" + "=" * 50)
    print("=== 全公演の取得結果 ===")
    print("取得対象:", len(results))
    print("成功:", success)
    print("要確認:", failed)
    print("保存先:", filename)
    print("=" * 50)


if __name__ == "__main__":
    main()
