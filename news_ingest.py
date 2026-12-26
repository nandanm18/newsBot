"""Collect news from RSS and NewsData.io into ChromaDB, then search it.

Usage:
  python news_ingest.py                     # fetch latest news
  python news_ingest.py "RBI interest rate" # search stored news
"""
import calendar
import hashlib
import os
import sys
import time

import chromadb
import feedparser
import requests
from dotenv import load_dotenv
import threading


load_dotenv()
FEEDS = [
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://www.thehindu.com/news/national/feeder/default.rss",
    "https://www.thehindu.com/news/international/feeder/default.rss",
    "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml",
    "https://feeds.bbci.co.uk/news/world/asia/rss.xml",
]
KEEP_SECONDS = 30 * 24 * 60 * 60

db = chromadb.PersistentClient(path="./news_db")
collection = db.get_or_create_collection("news")

 
def from_rss():
    for url in FEEDS:
        feed = feedparser.parse(url)
        if not feed.entries:
            print(f"No items from {url}")
        for e in feed.entries:
            t = e.get("published_parsed")
            yield {
                "title": e.get("title", ""),
                "summary": e.get("summary", ""),
                "url": e.get("link", ""),
                "published": calendar.timegm(t) if t else int(time.time()),
                "source": feed.feed.get("title", url),
            }


def from_newsdata():
    key = os.getenv("NEWSDATA_API_KEY")
    if not key:
        print("NEWSDATA_API_KEY not set, skipping API")
        return
    try:
        r = requests.get(
            "https://newsdata.io/api/1/latest",
            params={"apikey": key, "country": "in", "language": "en"},
            timeout=20,
        )
        r.raise_for_status()
    except requests.RequestException as err:
        # don't print err: it can include the URL with your key
        print("NewsData.io request failed:", type(err).__name__)
        return
    for a in r.json().get("results", []):
        try:
            parsed = time.strptime(a["pubDate"], "%Y-%m-%d %H:%M:%S")
            published = calendar.timegm(parsed)
        except (KeyError, TypeError, ValueError):
            published = int(time.time())
        yield {
            "title": a.get("title") or "",
            "summary": a.get("description") or "",
            "url": a.get("link") or "",
            "published": published,
            "source": a.get("source_id") or "newsdata",
        }


def ingest():
    cutoff = int(time.time()) - KEEP_SECONDS
    items = {}
    for a in [*from_rss(), *from_newsdata()]:
        if a["url"] and a["published"] >= cutoff:
            items[hashlib.sha256(a["url"].encode()).hexdigest()] = a
    if items:
        collection.upsert(
            ids=list(items),
            documents=[f"{a['title']}\n{a['summary']}" for a in items.values()],
            metadatas=[
                {k: a[k] for k in ("url", "published", "source")}
                for a in items.values()
            ],
        )
    collection.delete(where={"published": {"$lt": cutoff}})
    print(f"Saved {len(items)} articles, {collection.count()} in database")


def search(question, days=7):
    res = collection.query(
        query_texts=[question],
        n_results=5,
        where={"published": {"$gte": int(time.time()) - days * 86400}},
    )
    for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
        date = time.strftime("%d %b %Y", time.gmtime(meta["published"]))
        print(f"\n[{date}] {meta['source']}\n{doc}\n{meta['url']}")

REFRESH_MINUTES = 30


def auto_refresh():
    while True:
        try:
            ingest()
        except Exception as err:
            print("Refresh failed:", err)
        time.sleep(REFRESH_MINUTES * 60)


threading.Thread(target=auto_refresh, daemon=True).start()

if __name__ == "__main__":
    history = []
    print("Ask about the news. Type 'exit' to quit.")

    while True:
        question = input("\nYou: ").strip()
        if question.lower() == "exit":
            break
        if not question:
            continue
        try:
            reply = answer(question, "\n".join(history[-6:]))
        except Exception as err:
            print("Something went wrong:", err)
            continue
        print("\nBot:", reply)
        history += [f"User: {question}", f"Bot: {reply}"]
