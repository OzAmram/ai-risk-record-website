"""Print search queries that fetch the rest of each thread a member started.

The keyword search only returns posts containing a keyword such as "AI", so later
posts in a thread can be missed. For posts collected since a given time, this reads
the saved raw responses, finds each thread (conversation), and prints one query per
group of threads asking for every post in them written by the same accounts.

    python3 collector/thread_queries.py --db data/posts.sqlite --since 2026-11-23T16:25:31
Each printed line is then passed to collector/search.py with --query.
"""
import argparse
import json
import sqlite3

parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
parser.add_argument("--db", required=True)
parser.add_argument("--since", required=True, help="Only posts created after this ISO time")
parser.add_argument("--max-query-len", type=int, default=1024)
args = parser.parse_args()

db = sqlite3.connect(args.db)
rows = db.execute("SELECT id, handle, raw_file FROM posts WHERE created_at > ?", (args.since,)).fetchall()
conversation = {}
for raw_file in {r[2] for r in rows}:
    with open(raw_file) as f:
        for post in json.load(f)["response"].get("data", []):
            conversation[post["id"]] = post["conversation_id"]
threads = sorted({(conversation[i], handle) for i, handle, _ in rows})


def build(group):
    ids = " OR ".join("conversation_id:" + c for c in sorted({c for c, _ in group}))
    handles = " OR ".join("from:" + h for h in sorted({h for _, h in group}))
    return f"({ids}) ({handles}) -is:retweet"


group = []
for thread in threads:
    if group and len(build(group + [thread])) > args.max_query_len:
        print(build(group))
        group = []
    group.append(thread)
if group:
    print(build(group))
