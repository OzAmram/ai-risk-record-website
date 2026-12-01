"""Handle labels for newly collected posts without relabelling old ones.

After classify/export_chunks.py has rewritten the input files:

  list:   write the posts that have no label yet to one JSON file per --per posts
      python3 classify/new_labels.py list --input data/classify/input --output data/classify/output --new <folder> --per 60
  apply:  read label files from <folder>/labels_*.json and rewrite every output file
          so it lines up with its input file (old labels kept unchanged)
      python3 classify/new_labels.py apply --input data/classify/input --output data/classify/output --new <folder>
"""
import argparse
import glob
import json
import os
import sys

parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
parser.add_argument("mode", choices=["list", "apply"])
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--new", required=True)
parser.add_argument("--per", type=int, default=60)
args = parser.parse_args()

labels = {}
for path in glob.glob(os.path.join(args.output, "*.json")):
    for label in json.load(open(path)):
        labels[label["id"]] = label
inputs = {os.path.basename(p): json.load(open(p)) for p in sorted(glob.glob(os.path.join(args.input, "*.json")))}

if args.mode == "list":
    os.makedirs(args.new, exist_ok=True)
    new = [dict(post, bioguide=name.split("_")[0]) for name, posts in inputs.items() for post in posts if post["id"] not in labels]
    for n in range(0, len(new), args.per):
        with open(os.path.join(args.new, f"posts_{n // args.per + 1}.json"), "w") as f:
            json.dump(new[n:n + args.per], f, ensure_ascii=False, indent=1)
    print(f"{len(new)} posts without a label, written to {args.new}")
else:
    added = 0
    for path in sorted(glob.glob(os.path.join(args.new, "labels_*.json"))):
        for label in json.load(open(path)):
            if label["id"] in labels:
                sys.exit(f"{label['id']} in {path} already has a label")
            labels[label["id"]] = label
            added += 1
    missing = [post["id"] for posts in inputs.values() for post in posts if post["id"] not in labels]
    if missing:
        sys.exit(f"{len(missing)} posts still have no label, e.g. {missing[:3]}")
    for name, posts in inputs.items():
        with open(os.path.join(args.output, name), "w") as f:
            json.dump([labels[post["id"]] for post in posts], f, ensure_ascii=False, indent=1)
    print(f"{added} new labels added; {len(inputs)} output files rewritten")
