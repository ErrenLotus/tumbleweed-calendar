
import requests
from bs4 import BeautifulSoup
from datetime import date
import re

BASE_URL = "https://tumbleweed.jp/event/"

TEST_URLS = [
    "https://tumbleweed.jp/event/zombie-labo/",
    "https://tumbleweed.jp/event/sasshin/",
    "https://tumbleweed.jp/event/unlock/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def get_venue(soup):
    """
    公演ページから店舗名を取得する
    """

    h1 = soup.find("h1")

    if h1 is None:
        return None

    # 店舗情報のブロックを探す
    venue_block = h1.find_next(
        "div",
        attrs={"data-has-url": "true"}
    )

    if venue_block is None:
        return None

    # 店舗ページへのリンクを探す
    link = venue_block.find(
        "a",
        href=lambda href: href and href.startswith("/place/")
    )

    if link is None:
        return None

    # title属性から店舗名を取得
    venue = link.get("title", "").strip()

    if venue:
        return venue

    # titleがない場合はブロック内のテキストを取得
    return venue_block.get_text(" ", strip=True) or None


def extract_schedule(url):

    response = requests.get(
        url,
        headers=HEADERS,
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
    venue = get_venue(soup)

    # SCHEDULEの見出しを探す
    heading = None

    for h3 in soup.find_all("h3"):

        if h3.get_text(strip=True).upper() == "SCHEDULE":
            heading = h3
            break

    if heading is None:

        return {
            "title": title,
            "venue": venue,
            "url": url,
            "start": None,
            "end": None,
            "error": "SCHEDULEが見つかりません"
        }

    # 見出しを含むブロックの次の要素を取得
    header_block = heading.parent

    schedule_block = header_block.find_next_sibling("div")

    if schedule_block is None:

        return {
            "title": title,
            "venue": venue,
            "url": url,
            "start": None,
            "end": None,
            "error": "日程ブロックが見つかりません"
        }

    # 日付が記載されたspanを取得
    spans = schedule_block.find_all("span")

    tokens = [
        span.get_text(strip=True)
        for span in spans
    ]

    # 年と月日を読み取る
    found_dates = []

    current_year = None

    for token in tokens:

        # 年：2026.
        year_match = re.fullmatch(
            r"(\d{4})\.",
            token
        )

        if year_match:

            current_year = int(year_match.group(1))
            continue

        # 月日：12.25
        date_match = re.fullmatch(
            r"(\d{1,2})\.(\d{1,2})",
            token
        )

        if date_match and current_year:

            month = int(date_match.group(1))
            day = int(date_match.group(2))

            found_dates.append(
                date(current_year, month, day)
            )

    if len(found_dates) < 2:

        return {
            "title": title,
            "venue": venue,
            "url": url,
            "start": None,
            "end": None,
            "error": f"日付を2つ取得できませんでした: {tokens}"
        }

    return {
        "title": title,
        "venue": venue,
        "url": url,
        "start": found_dates[0],
        "end": found_dates[1],
        "error": None
    }


# ==============================
# 実行テスト
# ==============================

print("=== 公演情報の統合取得テスト ===")

for url in TEST_URLS:

    print("\n" + "=" * 55)

    try:

        result = extract_schedule(url)

        print("公演名：", result["title"])
        print("店舗名：", result["venue"])
        print("URL：", result["url"])

        if result["error"]:

            print("取得結果：", result["error"])

        else:

            print("開催開始日：", result["start"])
            print("開催終了日：", result["end"])
            print("取得結果：成功！")

    except Exception as e:

        print("エラー：", e)

print("\n=== テスト終了 ===")
