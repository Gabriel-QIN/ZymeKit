"""Build the migration index from the All tools article and matching source manifests."""

import argparse
import csv
import html
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {"prime": "probe_metal_site", "uniprot": "uniprot_function_search"}


def slug(label):
    return re.sub(r"[^a-z0-9]+", "_", label.lower().replace("&", " and ")).strip("_")


def extract(source):
    article = source.split("<article", 1)[1].split("</article>", 1)[0]
    options = [html.unescape(x) for x in re.findall("<option>(.*?)</option>", article)]
    cards = re.findall(
        r'<a class="card" data-mod="([^"]+)" data-cats="([^"]+)".*?href="/docs/library/([a-z0-9_]+)/.*?<strong>(.*?)</strong>',
        article,
        re.DOTALL,
    )
    labels = {html.unescape(c) for _, cats, _, _ in cards for c in cats.split("|")}
    categories = [c for c in options if c in labels]
    if (
        not cards
        or len({x[2] for x in cards}) != len(cards)
        or len(categories) != len(labels)
    ):
        raise ValueError("Incomplete or duplicate website catalog")
    for number, (module, cats, web, title) in enumerate(cards, 1):
        key = ALIASES.get(web, web)
        src = ROOT.parent / "tools/tools" / key
        m = yaml.safe_load((src / "method.yaml").read_text())
        module, cats, title = map(html.unescape, (module, cats, title))
        if (m["order"], m["module"], m["category"], m["title"], m["id"]) != (
            number,
            module,
            cats,
            title,
            key,
        ):
            raise ValueError(f"Resolve catalog change for {key} before updating")
        yield [
            number,
            module,
            cats,
            slug(cats.split("|")[0]),
            web,
            key,
            title,
            m["code"]["mode"],
            categories.index(cats.split("|")[0]) + 1,
        ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    import sys

    rows = list(extract(args.html.read_text()))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "order",
            "module",
            "categories",
            "category",
            "web_id",
            "id",
            "title",
            "mode",
            "category_order",
        ]
    )
    writer.writerows(rows)
