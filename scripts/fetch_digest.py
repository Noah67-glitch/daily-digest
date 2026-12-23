"""每日情报站：抓取 RSS → 去重打分 → 翻成中文 → 写入 data/digest.json

在自己电脑上运行：
    pip install -r requirements.txt
    python scripts/fetch_digest.py

新闻源和关键词都在 sources.py 里，平时不需要改这个文件。
"""

from __future__ import annotations

import calendar
import hashlib
import html
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

import feedparser

from sources import BORING_WORDS, CATEGORIES, PROTECTED_TERMS, SOURCES

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "digest.json"
LOCAL_TZ = timezone(timedelta(hours=8))  # 马来西亚时间，和北京时间一样

PER_CATEGORY = 8      # 每个分类最多几条
MIN_PER_CATEGORY = 5  # 少于这个数，就用上一次的内容补
SOURCE_LIMIT = 3      # 同一个源默认最多入选几条
TIMEOUT = 15          # 连接超时（秒）
USER_AGENT = "Mozilla/5.0 (compatible; DailyDigest/1.0; personal RSS reader)"

GOOGLE_URL = "https://translate.googleapis.com/translate_a/single"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"


# ================================================================ 下载


def http_get(url: str, max_bytes: int = 8_000_000) -> bytes:
    """下载一个网址。连不上、太慢都会抛出错误，由调用的地方处理。"""
    url = urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]|")
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/html;q=0.8, */*;q=0.5",
        "Accept-Encoding": "gzip",
    })
    deadline = time.monotonic() + TIMEOUT * 2
    body = b""
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        while len(body) < max_bytes and (chunk := response.read1(65536)):
            body += chunk
            if time.monotonic() > deadline:
                raise TimeoutError
        if response.headers.get("Content-Encoding", "").lower() == "gzip":
            body = zlib.decompressobj(zlib.MAX_WBITS | 16).decompress(body)
    return body


def explain(error: Exception) -> str:
    """把错误翻成一句看得懂的话，显示在网页底部。"""
    if isinstance(error, urllib.error.HTTPError):
        return f"网站拒绝访问（HTTP {error.code}）" if error.code in (401, 403, 429) else f"网站出错（HTTP {error.code}）"
    if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
        return "超时"
    if isinstance(error, (urllib.error.URLError, ConnectionError)):
        return "连不上"
    return f"读取失败（{type(error).__name__}）"


def fetch_source(source: dict) -> tuple[list, str]:
    """抓一个源，返回 (条目, 错误说明)。任何错误都只影响这一个源。"""
    error = ""
    for url in source["urls"]:
        for attempt in range(2):
            try:
                entries = feedparser.parse(io.BytesIO(http_get(url))).entries
                if entries:
                    return entries, ""
                error = "没有读到内容"
                break
            except Exception as exc:  # 故意全部接住：一个源坏了不能拖垮整个脚本
                error = explain(exc)
                if isinstance(exc, urllib.error.HTTPError) and exc.code < 500:
                    break  # 被拒绝就别再试同一个地址
                if attempt == 0:
                    time.sleep(2)
    return [], error


# ================================================================ 文字清理

# RSS 摘要里常见的广告和套话
NOISE = [re.compile(pattern, re.I | re.S) for pattern in (
    r"\bThe post\b.{0,300}?\b(?:appeared first|first appeared) on\b.*$",
    r"\bRead the full article on\b.*$",
    r"\b(?:Read more|Continue reading|Keep reading)\b[^.!?]{0,80}$",
    r"\bArticle URL:\s*\S+|\bComments URL:\s*\S+|\bPoints:\s*\d+|#\s*Comments:\s*\d+",
    r"https?://[!-~]+",
    r"^IT之家\s*\d+\s*月\s*\d+\s*日消息，|感谢IT之家网友.{0,60}?线索投递！",
    r"Matrix\s*首页推荐.*?(?:略作修改。|个人观点.{0,8}$)",
    r"#欢迎关注爱范儿.*$",
    r"点击查看原文\s*>?|查看全文\s*$",
    r"(?:^|(?<=\s))>\s",
    r"(?<=[.!?。！？])\s*\[?(?:…|\.{3})\]?\s*$",
)]

# 整行都没用的内容：广告、作者栏、网站名
USELESS_LINE = re.compile(r"-{3,}.*|作者[／/｜|].*|文[／/｜|].*|本文(?:轉載自|转载自|由).*|GameFromScratch\.com", re.I)

CJK = "\u2e80-\u9fff\uff00-\uffef"
ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "st", "vs", "e.g", "i.e", "u.s", "u.k", "no", "inc", "ltd", "jr", "prof"}


def html_to_text(raw: str) -> str:
    """去掉 HTML 标签、标题、图表和套话，剩下干净的正文。"""
    raw = re.sub(r"<(script|style|figure|table|video|iframe|h[1-6])\b.*?</\1>", " ", raw, flags=re.I | re.S)
    raw = re.sub(r"<(?:br|/?p|/?div|/?li|/?blockquote)\b[^>]*>", "\n", raw, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", raw))
    text = re.sub(r"[\u200b-\u200f\ufeff]", "", text)
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line and not USELESS_LINE.fullmatch(line)]
    # 列表、小标语常常没有句号，补一个，免得和下一行粘在一起
    for i, line in enumerate(lines[:-1]):
        if re.search(r"[\u4e00-\u9fffA-Za-z0-9]$", line):
            lines[i] += "。" if re.search(r"[\u4e00-\u9fff]", line) else "."
    text = " ".join(lines)
    for pattern in NOISE:
        text = pattern.sub(" ", text)
    text = re.sub(r"(?:^|\s)[.。]+(?=\s|$)", " ", text)  # 套话删掉后剩下的孤零零的句号
    text = re.sub(r"\s+", " ", text)
    return re.sub(rf"(?<=[{CJK}]) (?=[{CJK}])", "", text).strip()


def clean_title(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"</?[A-Za-z][^>]*>", "", raw))).strip()


def drop_repeated_title(text: str, title: str) -> str:
    """有些源会在正文开头再写一遍标题，去掉它。"""
    if len(title) < 15 or not text.lower().startswith(title.lower()):
        return text
    rest = text[len(title):]
    match = re.match(r"[\s.。:：\-–—]*(?=[A-Z\"“‘《「\u4e00-\u9fff]|$)", rest)
    return rest[match.end():] if match else text


def split_sentences(text: str, chinese: bool) -> list[str]:
    if chinese:
        return [s.strip() for s in re.findall(r"[^。！？!?]+(?:[。！？!?]+[”」』）\"]*|$)", text) if s.strip()]
    parts, start = [], 0
    for match in re.finditer(r"[.!?]+[\"”’')\]]*\s+(?=[\"“‘'(\[]?[A-Z0-9])", text):
        word = re.search(r"[A-Za-z.]+$", text[start:match.start()])
        if word and (word[0].lower() in ABBREVIATIONS or len(word[0]) == 1):
            continue  # “Mr. Smith”“U.S. Army”里的点不是句号
        parts.append(text[start:match.end()].strip())
        start = match.end()
    return [part for part in [*parts, text[start:].strip()] if part]


def shorten(text: str, chinese: bool) -> str:
    """取开头 2～3 句话当摘要。"""
    sentences = split_sentences(text, chinese)
    complete = [s for s in sentences if re.search(r"[。！？.!?][”」』）\"’')\]]*$", s) and not s.endswith("...")]
    enough, limit = (60, 150) if chinese else (180, 420)
    picked = ""
    for count, sentence in enumerate((complete or sentences)[:3], start=1):
        if picked and len(picked) + len(sentence) > limit:
            break
        picked += sentence if chinese or not picked else " " + sentence
        if count >= 2 and len(picked) >= enough:
            break
    if len(picked) > limit:  # 单独一句就太长：在标点或空格处截断
        cut = picked[:limit]
        cut = cut[:max(cut.rfind(mark) for mark in ("，、；" if chinese else " "))] or cut
        picked = cut.rstrip("，、；,;: ") + "…"
    return picked


def is_useful(summary: str, chinese: bool) -> bool:
    return len(summary) >= (15 if chinese else 50)


# ================================================================ 整理条目


def word_pattern(words: list[str], flags: int = re.I) -> re.Pattern:
    """英文按整个单词匹配，中文直接匹配。"""
    latin = [re.escape(w) for w in sorted(words, key=len, reverse=True) if w.isascii()]
    chinese = [re.escape(w) for w in words if not w.isascii()]
    parts = [rf"(?<![A-Za-z0-9])(?:{'|'.join(latin)})(?![A-Za-z0-9])"] if latin else []
    return re.compile("|".join(parts + chinese), flags)


for _category in CATEGORIES:
    _category["pattern"] = word_pattern(_category["keywords"])
BORING = re.compile(word_pattern(BORING_WORDS).pattern + r"|\bsave (?:up to )?\$\d|\$\d+ off\b|\d% off\b", re.I)
PROTECTED = word_pattern(PROTECTED_TERMS, 0)

STOP_WORDS = set(
    "a an and are as at be by can could do does for from get gets has have how in into is it its new not "
    "now of on or our out s so than that the their this to up us was were what when why will with you your "
    "says said just more about after over first".split()
)


def title_tokens(title: str) -> set[str]:
    """把标题拆成关键词，用来判断两条新闻是不是同一件事。"""
    title = html.unescape(title).lower().replace("’", "'")
    words = {re.sub(r"'s?$", "", w) for w in re.findall(r"[a-z0-9]+(?:[.'\-][a-z0-9]+)*", title)}
    tokens = {w for w in words if w and w not in STOP_WORDS}
    for run in re.findall(r"[\u4e00-\u9fff]+", title):  # 中文没有空格，每两个字算一个词
        tokens |= {run[i:i + 2] for i in range(max(1, len(run) - 1))}
    return tokens


def same_story(a: dict, b: dict) -> bool:
    shared = a["tokens"] & b["tokens"]
    if len(shared) < 2:
        return False
    if len(shared) / min(len(a["tokens"]), len(b["tokens"])) >= 0.6:
        return True
    # 一中一英报道同一件事：产品名和版本号都对得上
    names = {t for t in shared if t.isascii()}
    return a["chinese"] != b["chinese"] and len(names) >= 2 and any(c.isdigit() for t in names for c in t)


def clean_url(url: str) -> str:
    """去掉 utm_ 之类的跟踪参数，这样同一篇文章只有一个地址。"""
    parts = urllib.parse.urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        return ""
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query) if not k.lower().startswith("utm_")]
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), ""))


def build_item(entry: dict, source: dict, category: dict, now: datetime) -> dict | None:
    """把一条 RSS 变成我们要的格式。不合格（太旧、没标题、不相关）就返回 None。"""
    title = clean_title(entry.get("title", ""))
    url = clean_url(entry.get("link", ""))
    stamp = entry.get("published_parsed") or entry.get("updated_parsed")
    if not (title and url and stamp):
        return None
    published = datetime.fromtimestamp(calendar.timegm(stamp), timezone.utc)
    age_hours = (now - published).total_seconds() / 3600
    if not -1 <= age_hours <= category["max_age_days"] * 24:  # 有些网站会提前写好未来的时间，也跳过
        return None

    chinese = source["lang"].startswith("zh")
    brief = drop_repeated_title(html_to_text(entry.get("summary", "")), title)
    full = html_to_text(entry["content"][0].get("value", "")) if entry.get("content") else ""
    full = drop_repeated_title(full, title)
    cut_off = re.search(r"(?:…|\.\.\.)\W*$", brief)
    summary = shorten(full if (cut_off or len(brief) < 80) and len(full) > len(brief) else brief, chinese)

    pattern = category["pattern"]
    in_title = {m.lower() for m in pattern.findall(title)}
    in_summary = {m.lower() for m in pattern.findall(summary)}
    if source.get("strict") and not (in_title or in_summary):
        return None

    raw_summary = entry.get("summary", "")
    points = re.search(r"Points:\s*(\d+)", raw_summary)
    comments = re.search(r"# Comments:\s*(\d+)", raw_summary)
    points = int(points[1]) if points else 0

    # 打分 = 新鲜度（0～10）+ 命中关键词（0～8）+ Hacker News 热度（0～5），再乘以源的权重
    score = 10 * 0.5 ** (max(age_hours, 0) / category["half_life_hours"])
    score += min(8, 2 * len(in_title) + len(in_summary - in_title))
    score += min(5, points / 100)
    score = score * source.get("weight", 1) - (12 if BORING.search(title) else 0)

    return {
        "id": hashlib.sha1(url.encode()).hexdigest()[:12],
        "category": category["id"],
        "source": source["name"],
        "title": title,
        "summary": summary,
        "url": url,
        "published": published,
        "points": points,
        "comments": int(comments[1]) if comments else 0,
        # 下面几项只在脚本里用，不会写进 digest.json
        "lang": source["lang"],
        "chinese": chinese,
        "limit": source.get("limit", SOURCE_LIMIT),
        "score": score,
        "topics": in_title - {"ai"},
        "tokens": title_tokens(title),
    }


def pick(candidates: list[dict], already: list[dict]) -> list[dict]:
    """从一个分类里挑出最好的几条：去重，限制同一个源，也不让同一个话题刷屏。"""
    pool, chosen = list(candidates), []
    while pool and len(chosen) < PER_CATEGORY:
        best = max(pool, key=lambda i: i["score"] - 3 * sum(bool(i["topics"] & c["topics"]) for c in chosen))
        pool.remove(best)
        if sum(c["source"] == best["source"] for c in chosen) >= best["limit"]:
            continue
        if any(best["id"] == c["id"] or same_story(best, c) for c in already + chosen):
            continue
        chosen.append(best)
    return chosen


# ================================================================ 补摘要


class MetaReader(HTMLParser):
    """只读网页 <head> 里的简介，和微信、Discord 生成链接预览的方法一样。"""

    def __init__(self) -> None:
        super().__init__()
        self.found: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "meta":
            info = {key: value or "" for key, value in attrs}
            name = (info.get("property") or info.get("name", "")).lower()
            self.found.setdefault(name, info.get("content", ""))


def add_missing_summary(item: dict) -> None:
    """RSS 没给摘要时（Hacker News 常见），去原文网页拿一句简介。拿不到也没关系。"""
    if is_useful(item["summary"], item["chinese"]):
        return
    try:
        page = http_get(item["url"], max_bytes=400_000)
        charset = re.search(rb"charset=[\"']?([\w-]+)", page[:4000])
        reader = MetaReader()
        reader.feed(page.decode(charset[1].decode() if charset else "utf-8", "replace"))
        for name in ("og:description", "description", "twitter:description"):
            summary = shorten(html_to_text(reader.found.get(name, "")), item["chinese"])
            if is_useful(summary, item["chinese"]):
                item["summary"] = summary
                return
    except Exception:  # 打不开就算了，下面有备用说法
        pass


def fallback_summary(item: dict) -> str:
    if item["points"]:
        return f"这个来源没有提供摘要。它在 Hacker News 上有 {item['points']} 分、{item['comments']} 条评论。"
    return "这个来源没有提供摘要，点开原文看看。"


# ================================================================ 翻译


class Translator:
    """免费翻译：先用 Google，失败再用 MyMemory，都不行就保留原文。"""

    def __init__(self) -> None:
        self.engines = [self.google, self.mymemory]
        self.failures = {engine.__name__: 0 for engine in self.engines}

    def google(self, text: str, lang: str) -> str:
        query = urllib.parse.urlencode({"client": "gtx", "sl": lang, "tl": "zh-CN", "dt": "t", "q": text})
        data = json.loads(http_get(f"{GOOGLE_URL}?{query}"))
        return "".join(part[0] for part in data[0] if part and part[0])

    def mymemory(self, text: str, lang: str) -> str:
        query = urllib.parse.urlencode({"q": text[:480], "langpair": f"{lang}|zh-CN"})
        data = json.loads(http_get(f"{MYMEMORY_URL}?{query}"))
        result = data["responseData"]["translatedText"] or ""
        # 额度用完时，它会把英文警告当成“译文”返回，要拦下来
        if str(data.get("responseStatus")) != "200" or "MYMEMORY WARNING" in result:
            raise ValueError("额度用完")
        return result

    def translate(self, text: str, lang: str) -> str | None:
        """翻译一段文字，失败返回 None。产品名先换成代号，翻完再换回来。"""
        names: list[str] = []

        def hide(match: re.Match) -> str:
            names.append(match[0])
            return f"XA{len(names) - 1}X"

        hidden = PROTECTED.sub(hide, text)
        for engine in self.engines:
            if self.failures[engine.__name__] >= 3:
                continue  # 连续失败 3 次，今天就不再用它
            try:
                result = engine(hidden, lang)
                self.failures[engine.__name__] = 0
            except Exception as exc:
                self.failures[engine.__name__] += 1
                print(f"  翻译失败（{engine.__name__}）：{explain(exc)}")
                continue
            finally:
                time.sleep(0.3)  # 别太快，免得被限流
            result, count = re.subn(
                r"[Xx]\s?[Aa]\s?(\d+)\s?[Xx]",
                lambda m: names[int(m[1])] if int(m[1]) < len(names) else m[0], result)
            if count >= len(names) and re.search(r"[\u4e00-\u9fff]", result):
                return re.sub(r"(?<=[，。！？；：、]) +", "", result).strip()
        return None


def translate_item(item: dict, translator: Translator, cache: dict[str, dict]) -> None:
    item["title_original"] = None
    if item["lang"] == "zh-CN":
        item["summary"] = item["summary"] or fallback_summary(item)
        return

    title, summary = item["title"], item["summary"]
    # 原文或保护名单变了，text_id 就会变，这时才重新翻译
    source_text = title + summary + "|".join(PROTECTED.findall(title + summary))
    item["text_id"] = hashlib.sha1(source_text.encode()).hexdigest()[:8]
    old = cache.get(item["id"])
    if old and old["title_original"] == title and (not summary or old.get("text_id") == item["text_id"]):
        item.update(title_original=title, title=old["title"], summary=old["summary"], text_id=old.get("text_id"))
        return

    both = translator.translate(f"{title}\n{summary}", item["lang"]) if summary else None
    lines = [line.strip() for line in both.split("\n") if line.strip()] if both else []
    if len(lines) != 2:  # 标题和摘要没分开，就各翻各的
        lines = [translator.translate(title, item["lang"]), translator.translate(summary, item["lang"]) if summary else ""]

    item["untranslated"] = not lines[0]
    if lines[0] and lines[0] != title:
        item["title_original"], item["title"] = title, lines[0]
    item["summary"] = lines[1] or summary or fallback_summary(item)


# ================================================================ 主流程


def load_previous() -> dict:
    try:
        return json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def top_up(chosen: list[dict], previous: dict, category: dict, everything: list[dict], now: datetime) -> list[dict]:
    """今天的内容不够时，用上一次的补到 5 条，分类就不会空着。"""
    for old in previous.get("items", []):
        if len(chosen) >= MIN_PER_CATEGORY:
            break
        if old["category"] != category["id"]:
            continue
        published = datetime.fromisoformat(old["published_at"])
        if now - published > timedelta(days=category["max_age_days"] * 2):
            continue
        item = {**old, "published": published, "chinese": not old.get("title_original"),
                "tokens": title_tokens(old.get("title_original") or old["title"]), "done": True}
        if not any(item["id"] == c["id"] or same_story(item, c) for c in everything + chosen):
            chosen.append(item)
    return chosen


def report(statuses: list[dict], items: list[dict], untranslated: int) -> None:
    """在日志和 GitHub Actions 的运行页面里留一份小结。"""
    lines = [f"共 {len(items)} 条，{sum(s['ok'] for s in statuses)}/{len(statuses)} 个源正常，{untranslated} 条没翻译成功"]
    lines += [f"- {s['name']}：{s['error']}" for s in statuses if not s["ok"]]
    print("\n".join(lines))
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as file:
            file.write("### 今天的抓取结果\n\n" + lines[0] + "\n\n" + "\n".join(lines[1:]) + "\n")


def main() -> None:
    now = datetime.now(timezone.utc)
    previous = load_previous()

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(fetch_source, SOURCES))
    statuses = [{"name": s["name"], "ok": not error, "error": error} for s, (_, error) in zip(SOURCES, results)]

    if not any(entries for entries, _ in results):
        print("::warning::所有新闻源都没连上，这次保留上一次的数据。")
        return

    # 每个分类各挑几条；所有分类一起去重，同一件事不会出现两次
    columns: list[list[dict]] = []
    everything: list[dict] = []
    for category in CATEGORIES:
        candidates = []
        for source, (entries, _) in zip(SOURCES, results):
            if source["category"] != category["id"]:
                continue
            for entry in entries:
                try:
                    if item := build_item(entry, source, category, now):
                        candidates.append(item)
                except Exception as exc:  # 单条格式奇怪就跳过这一条
                    print(f"  跳过一条 {source['name']}：{type(exc).__name__}")
        chosen = top_up(pick(candidates, everything), previous, category, everything, now)
        everything += chosen
        columns.append(chosen)

    fresh = [item for item in everything if not item.get("done")]
    cache = {old["id"]: old for old in previous.get("items", []) if old.get("title_original")}
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(add_missing_summary, fresh))
    translator = Translator()
    for item in fresh:
        translate_item(item, translator, cache)

    # “全部”页的顺序：每个分类的第 1 名，再来每个分类的第 2 名……
    ordered = [column[rank] for rank in range(PER_CATEGORY) for column in columns if rank < len(column)]
    items = [{
        "id": item["id"],
        "category": item["category"],
        "source": item["source"],
        "title": item["title"],
        "title_original": item["title_original"],
        "summary": item["summary"],
        "url": item["url"],
        "published_at": item["published"].isoformat(timespec="seconds"),
        "points": item.get("points", 0),
        "text_id": item.get("text_id"),
    } for item in ordered]

    local_now = now.astimezone(LOCAL_TZ)
    digest = {
        "date": local_now.date().isoformat(),
        "generated_at": local_now.isoformat(timespec="seconds"),
        "categories": [{"id": c["id"], "name": c["name"]} for c in CATEGORIES],
        "items": items,
        "sources": statuses,
    }
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(digest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report(statuses, items, sum(item.get("untranslated", False) for item in fresh))


if __name__ == "__main__":
    main()
