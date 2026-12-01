"""Collect public arXiv metadata using only the Python standard library."""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = {"a": "http://www.w3.org/2005/Atom"}


def load_config(path):
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config.get("topics"), dict) or not config["topics"]:
        raise ValueError("topics must be a non-empty object")
    for name, categories in config["topics"].items():
        if not name or not isinstance(categories, list) or not categories:
            raise ValueError("Each topic needs a name and a list of categories")
        if any(not isinstance(c, str) or not re.fullmatch(r"cs\.[A-Z]{2}", c) for c in categories):
            raise ValueError("Use arXiv computer science categories, e.g. cs.AI")
    for key in ("lookback_days", "max_results", "retention_days", "max_saved_papers", "display_per_topic"):
        if type(config.get(key)) is not int or config[key] < 1:
            raise ValueError(f"{key} must be a positive integer")
    if config["max_results"] > 2000:
        raise ValueError("max_results must be <= 2000")
    if not isinstance(config.get("keywords"), list) or any(
        not isinstance(k, str) or not k.strip() or '"' in k or '\\' in k
        for k in config["keywords"]
    ):
        raise ValueError("keywords must be a list of non-empty phrases without quotes or backslashes")
    rules = config.get("topic_keyword_groups", {})
    if not isinstance(rules, dict) or set(rules) - set(config["topics"]):
        raise ValueError("topic_keyword_groups must reference configured topics")
    for groups in rules.values():
        if not isinstance(groups, list) or not groups:
            raise ValueError("Topic keyword rules need at least one group")
        for group in groups:
            if not isinstance(group, list) or not group or any(
                not isinstance(word, str) or not word.strip() or '"' in word or chr(92) in word
                for word in group
            ):
                raise ValueError("Each keyword group needs non-empty, unquoted phrases")
    return config


def build_query(config, now):
    categories = sorted({c for cats in config["topics"].values() for c in cats})
    parts = ["(" + " OR ".join("cat:" + c for c in categories) + ")"]
    if config["keywords"]:
        parts.append("(" + " OR ".join(
            f'(ti:"{word}" OR abs:"{word}")' for word in config["keywords"]
        ) + ")")
    start = now - timedelta(days=config["lookback_days"])
    parts.append(f"submittedDate:[{start:%Y%m%d%H%M} TO {now:%Y%m%d%H%M}]")
    return " AND ".join(parts)


def keyword_clause(words):
    return "(" + " OR ".join(f'(ti:"{word}" OR abs:"{word}")' for word in words) + ")"


def build_topic_query(config, topic, now):
    scoped = dict(config, topics={topic: config["topics"][topic]})
    parts = [build_query(scoped, now)]
    for group in config.get("topic_keyword_groups", {}).get(topic, []):
        parts.append(keyword_clause(group))
    return " AND ".join(parts)


def contains_phrase(text, phrase):
    # Normalize hyphenation/whitespace; word boundaries avoid LLM matching unrelated words.
    normalized_text = re.sub(r"[\W_]+", " ", text.casefold(), flags=re.UNICODE)
    normalized_phrase = re.sub(r"[\W_]+", " ", phrase.casefold(), flags=re.UNICODE).strip()
    return bool(normalized_phrase) and " " + normalized_phrase + " " in " " + normalized_text + " "


def matches_topic(paper, config, topic):
    if not set(paper["categories"]) & set(config["topics"][topic]):
        return False
    text = paper["title"] + " " + paper["summary"]
    return all(any(contains_phrase(text, word) for word in group)
               for group in config.get("topic_keyword_groups", {}).get(topic, []))


def collect_topics(config, now):
    fresh_by_id = {}
    stats = {}
    for index, topic in enumerate(config["topics"]):
        if index:
            time.sleep(3.2)
        fetched, total = parse_feed(fetch_feed(build_topic_query(config, topic, now), config["max_results"]))
        matching = [p for p in fetched if matches_topic(p, config, topic)]
        stats[topic] = {"total": total, "fetched": len(fetched), "matched": len(matching)}
        for paper in matching:
            previous = fresh_by_id.get(paper["id"])
            if previous is None or paper["updated"] >= previous["updated"]:
                fresh_by_id[paper["id"]] = paper
        print(f"{topic}: API matches={total}, fetched={len(fetched)}, classified={len(matching)}", flush=True)
    return list(fresh_by_id.values()), stats


def fetch_feed(query, max_results):
    params = urllib.parse.urlencode({
        "search_query": query, "start": 0, "max_results": max_results,
        "sortBy": "submittedDate", "sortOrder": "descending",
    })
    request = urllib.request.Request(
        "https://export.arxiv.org/api/query?" + params,
        headers={"User-Agent": "cs-paper-finder/1.0 (daily metadata collection)",
                 "Accept": "application/atom+xml"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def parse_feed(xml):
    root = ET.fromstring(xml)
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("Unexpected arXiv response; existing results were not changed")
    papers = []
    for entry in root.findall("a:entry", NS):
        entry_id = entry.findtext("a:id", "", NS)
        if "/api/errors" in entry_id:
            raise ValueError("arXiv API error: " + entry.findtext("a:summary", "", NS))
        match = re.search(r"/abs/(.+?)(?:v\d+)?$", entry_id)
        if not match:
            raise ValueError("Unexpected arXiv paper ID: " + entry_id)
        paper_id = match.group(1)
        papers.append({
            "id": paper_id,
            "title": " ".join(entry.findtext("a:title", "", NS).split()),
            "authors": [a.findtext("a:name", "", NS) for a in entry.findall("a:author", NS)],
            "summary": " ".join(entry.findtext("a:summary", "", NS).split()),
            "published": entry.findtext("a:published", "", NS),
            "updated": entry.findtext("a:updated", "", NS),
            "categories": [c.attrib["term"] for c in entry.findall("a:category", NS)],
            "url": "https://arxiv.org/abs/" + paper_id,
            "pdf": "https://arxiv.org/pdf/" + paper_id,
        })
    total = root.findtext("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
    return papers, int(total) if total is not None else len(papers)


def merge_papers(old, fresh, config, now):
    by_id = {p["id"]: p for p in old}
    for paper in fresh:
        previous = by_id.get(paper["id"])
        if previous is None or paper["updated"] >= previous["updated"]:
            by_id[paper["id"]] = paper
    cutoff = now - timedelta(days=config["retention_days"])
    retained = [p for p in by_id.values()
                if datetime.fromisoformat(p["published"].replace("Z", "+00:00")) >= cutoff]
    return sorted(retained, key=lambda p: (p["published"], p["id"]), reverse=True)[:config["max_saved_papers"]]


def md(text):
    # Feed content is untrusted: render it as plain text, including HTML.
    text = " ".join(text.split())
    return re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", text).replace("<", "&lt;").replace(">", "&gt;")


def render(papers, config, now, fresh_count, total, query_stats=None):
    lines = ["# 计算机论文速递", "",
             f"更新时间：{now:%Y-%m-%d %H:%M} UTC（北京时间 {(now + timedelta(hours=8)):%Y-%m-%d %H:%M}）", "",
             f"本次读取 {fresh_count} 篇；当前保存 {len(papers)} 篇。按首次提交时间倒序。", "",
             "来源：arXiv。包含预印本；收录不代表已通过同行评审。摘要为原文，未自动翻译。", ""]
    if query_stats is None and total > config["max_results"]:
        lines += [f"> 本次检索匹配 {total} 篇，仅读取最新 {config['max_results']} 篇，可能遗漏其他结果。可缩小方向、添加关键词或提高 max_results。", ""]
    for topic, categories in config["topics"].items():
        selected = [p for p in papers if matches_topic(p, config, topic)]
        lines += ["## " + md(topic), "", f"已保存 {len(selected)} 篇，展示最新 {config['display_per_topic']} 篇。", ""]
        groups = config.get("topic_keyword_groups", {}).get(topic, [])
        if groups:
            lines += ["筛选规则：标题或摘要须命中每一组中的至少一个关键词（组内 OR，组间 AND）。", ""]
            for index, group in enumerate(groups, 1):
                lines += [f"- 第 {index} 组：" + md(" / ".join(group))]
            lines += [""]
        if query_stats is not None:
            stat = query_stats[topic]
            lines += [f"本次该主题检索匹配 {stat['total']} 篇，读取 {stat['fetched']} 篇，关键词复核通过 {stat['matched']} 篇。", ""]
            if stat["total"] > config["max_results"]:
                lines += [f"> 本主题仅读取最新 {config['max_results']} 篇，可能遗漏其他结果。", ""]
        for paper in selected[:config["display_per_topic"]]:
            authors = ", ".join(paper["authors"][:6])
            if len(paper["authors"]) > 6:
                authors += " 等"
            lines += [f"### [{md(paper['title'])}]({paper['url']})", "",
                      f"{paper['published'][:10]} · {md(authors)}", "",
                      f"分类：{md(', '.join(paper['categories']))} · [PDF]({paper['pdf']})", "",
                      md(paper["summary"]), ""]
        if not selected:
            lines += ["暂无匹配论文。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "papers")
    args = parser.parse_args()
    config = load_config(args.config)
    now = datetime.now(timezone.utc)
    fresh, query_stats = collect_topics(config, now)
    total = sum(stat["total"] for stat in query_stats.values())
    data_path = args.output_dir / "papers.json"
    old = json.loads(data_path.read_text(encoding="utf-8")) if data_path.exists() else []
    papers = merge_papers(old, fresh, config, now)
    papers = [p for p in papers if any(matches_topic(p, config, topic) for topic in config["topics"])]
    document = render(papers, config, now, len(fresh), total, query_stats)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    data_path.write_text(json.dumps(papers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "latest.md").write_text(document, encoding="utf-8")
    print(f"Fetched {len(fresh)} of {total} matches; saved {len(papers)} papers")


if __name__ == "__main__":
    main()
