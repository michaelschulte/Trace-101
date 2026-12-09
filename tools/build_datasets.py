"""Write the dataset and trial counts on the start page.

Usage: python3 tools/build_datasets.py

Writes the totals and one line per method on site/index.html from the study
folders in studies/. A study counts once in the totals and once for each method
in study_info.methods; its trials are study_info.n_trials, read from
sample.json (run tools/crawl_zenodo.py first).
"""
import json, pathlib, re

METHODS = [("eye_tracking", "Eye-tracking"), ("mouse_tracking", "Mouse-tracking"),
           ("information_board", "Information boards"), ("verbal_protocol", "Verbal protocols"),
           ("physiological", "Physiological measures"), ("response_time", "Response times")]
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
