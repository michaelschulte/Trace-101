"""Rebuild the generated parts of the website.

Usage: python3 tools/build_datasets.py [path/to/final_include.csv]

Always: writes the dataset and trial counts on site/index.html (the totals and
one line per method) from the study folders in studies/. A study counts once
in the totals and once for each method in study_info.methods; its trials are
study_info.n_trials, read from sample.json (run tools/crawl_zenodo.py first).

With the screening list: also rebuilds the table on site/datasets.html.
"""
import csv, html, json, pathlib, re, sys
from urllib.parse import urlencode

NEW_ISSUE = "https://github.com/michaelschulte/Trace-101/issues/new?"

METHODS = [("eye_tracking", "Eye-tracking"), ("mouse_tracking", "Mouse-tracking"),
           ("information_board", "Information boards"), ("verbal_protocol", "Verbal protocols"),
           ("physiological", "Physiological measures"), ("response_time", "Response times")]
TASKS = {"preferential": "Preferential choice", "judgment_estimation": "Judgment",
         "social_strategic": "Social and strategic", "perceptual": "Perceptual",
         "categorisation": "Categorisation", "memory": "Memory",
         "linguistic": "Language", "other": "Other"}
ORDER = [m for m, _ in METHODS]
LABEL = dict(METHODS)

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
STUDIES = SITE.parent / "studies"


def write_counts():
    """Write the dataset and trial counts on site/index.html."""
    datasets = dict.fromkeys(ORDER + ["total"], 0)
    trials = dict(datasets)
    for folder in sorted(STUDIES.iterdir()):
        if not folder.is_dir() or folder.name.startswith(("_", ".")):
            continue
        sample = folder / "sample.json"
        if not sample.is_file():
            print(f"note: {folder.name} has no sample.json and is not counted (run tools/crawl_zenodo.py)")
            continue
        info = json.loads(sample.read_text(encoding="utf-8")).get("study_info") or {}
        n = info.get("n_trials")
        if not isinstance(n, int):
            print(f"note: {folder.name} has no study_info.n_trials; its trials are counted as 0")
            n = 0
        for key in ["total"] + [m for m in ORDER if m in (info.get("methods") or [])]:
            datasets[key] += 1
            trials[key] += n

    page = SITE / "index.html"
    text = page.read_text(encoding="utf-8")
    text, n = re.subn(r'(<dl class="total" id="totals"><div><dd>)[\d,]*(</dd><dt>datasets</dt></div><div><dd>)[\d,]*',
                      lambda m: f"{m.group(1)}{datasets['total']:,}{m.group(2)}{trials['total']:,}", text)
    assert n == 1, "totals not found on index.html"
    for method in ORDER:
        text, n = re.subn(r'(<p class="count" data-method="%s"><strong>)[\d,]*(</strong> datasets &emsp;<strong>)[\d,]*' % method,
                          lambda m: f"{m.group(1)}{datasets[method]:,}{m.group(2)}{trials[method]:,}", text)
        assert n == 1, f"count for {method} not found on index.html"
    page.write_text(text, encoding="utf-8")
    print(f"index.html: {datasets['total']} datasets, {trials['total']:,} trials")


write_counts()
if len(sys.argv) < 2:
    sys.exit()

rows = []
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")):
    methods = sorted({m.strip() for m in r["screen_methods"].split(",")}, key=ORDER.index)
    ready = r["licence_action"].startswith("ok")
    rows.append((ORDER.index(methods[0]), not ready, r["title"].strip().lower(), r, methods, ready))
rows.sort(key=lambda x: x[:3])

out = []
for _, _, _, r, methods, ready in rows:
    out.append(
        '          <tr data-method="%s" data-task="%s" data-licence="%s">'
        '<td><a href="%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td>'
        '<td class="claim"><a href="%s">Claim</a></td></tr>' % (
            " ".join(methods), r["decision_type"], "ready" if ready else "ask",
            html.escape(r["url"]), html.escape(" ".join(r["title"].split())),
            ", ".join(LABEL[m] for m in methods).capitalize(),
            TASKS[r["decision_type"]], "Compatible" if ready else "Ask authors",
            html.escape(NEW_ISSUE + urlencode({
                "template": "claim.yml", "title": "Claim: " + " ".join(r["title"].split()),
                "dataset": " ".join(r["title"].split()), "link": r["url"]}))))

page = SITE / "datasets.html"
text = page.read_text(encoding="utf-8")
text, n = re.subn(r"(<!-- datasets:start -->).*?(\s*<!-- datasets:end -->)",
                  lambda m: m.group(1) + "\n" + "\n".join(out) + m.group(2), text, flags=re.S)
assert n == 1, "markers not found"
text = re.sub(r'(<span id="shown">)\d+', r"\g<1>%d" % len(rows), text)
page.write_text(text, encoding="utf-8")
print(len(rows), "rows written")
