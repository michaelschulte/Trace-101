#!/usr/bin/env python3
"""Prepare the serial letter for the people on the shortlist.

Usage:  python3 outreach/make_letters.py

Reads   outreach/shortlist.html      (built by Trace101_Backend/scripts/build_shortlist.py)
        outreach/letter_template.txt (the letter, with {fields})
Writes  outreach/recipients.csv      one row per person: the merge fields and the finished
                                     subject and body, for any mail-merge tool
        outreach/letters.md          all letters one after another, to proofread
Caches  outreach/titles.json         full paper titles, looked up once from Crossref and OSF
                                     (the shortlist shortens them)

Edit a person's row in recipients.csv by hand only after the last run: the script
overwrites the file. To change the wording, edit the template or the texts below.
"""
import csv
import html
import json
import pathlib
import re
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
AGENT = {"User-Agent": "Trace-101 outreach script"}
SENDER = {"Michael": "Michael Schulte-Mecklenbeck", "Dirk": "Dirk U. Wulff"}
PARTNER = {"Michael": "Dirk Wulff", "Dirk": "Michael Schulte-Mecklenbeck"}

# One paragraph per request type of the shortlist (matched by the start of the text).
REQUESTS = {
    "data not public": "As far as we can tell, the trial-level data are not publicly available. "
                       "Would you be willing to contribute them to Trace-101?",
    "no public data found": "We could not find the data online. Do they still exist, and would you be "
                            "willing to contribute them to Trace-101?",
    "data on OSF without a licence": "The data are on OSF, but without a licence that allows reuse, so we cannot "
                                     "include them without you. Would you be willing to contribute them to Trace-101 "
                                     "yourself?",
    "data on OSF with a compatible licence": "Thank you for sharing the data openly on OSF. Would you convert them to "
                                             "the Trace-101 format yourself and add them to the database?",
    "data are public": "Thank you for making the data publicly available. Would you convert them to the Trace-101 "
                       "format yourself and add them to the database?",
    "only aggregate data published": "As far as we can tell, only aggregate data have been published. Would you be "
                                     "willing to contribute the trial-level process data to Trace-101?",
}


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def lookup(link, cache):
    """Full title of a DOI or OSF project, from the cache or the web; None if not found."""
    if link in cache:
        return cache[link]
    title = None
    try:
        if "doi.org/" in link:
            url = "https://api.crossref.org/works/" + link.split("doi.org/", 1)[1]
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
                title = (json.load(r)["message"].get("title") or [None])[0]
        elif "osf.io/" in link:
            node = link.rstrip("/").rsplit("/", 1)[1]
            url = f"https://api.osf.io/v2/nodes/{node}/"
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
                title = json.load(r)["data"]["attributes"]["title"]
    except (OSError, ValueError, KeyError):
        return None  # not cached: tried again next time
    title = text(title) if title else None
    cache[link] = title
    return title


def people():
    page = (HERE / "shortlist.html").read_text(encoding="utf-8")
    for priority, tier, row in re.findall(r'<tr data-priority="(\w+)" data-tier="(\w+)">(.*?)</tr>', page, re.S):
        cells = re.findall(r"<td>(.*?)</td>", row, re.S)
        name = text(re.search(r"<strong>(.*?)</strong>", cells[1]).group(1))
        emails = re.findall(r'mailto:([^"]+)"', cells[3])
        others = re.search(r'<span class="muted">([^<]*@[^<]*)</span>', cells[3])
        yield {
            "priority": priority,
            "tier": tier,
            "name": name,
            "institution": text(re.search(r'<span class="muted">(.*?)</span>', cells[1]).group(1)),
            "connection": text(cells[2].replace("<br>", "; ")),
            "email": emails[0] if emails else "",
            "other_emails": others.group(1) if others else "",
            "contacted_before": text(m.group(1)) if (m := re.search(r"contacted: (.*?)</strong>", cells[3])) else "",
            "request_type": text(cells[4].split("<br>")[0]),
            "papers": [text(p) for p in re.findall(r"<li>(.*?)</li>", cells[5], re.S)],
            "links": re.findall(r'href="([^"]+)"', cells[5]),
        }


def sender_of(p):
    """Who signs: the one of us with more joint papers, or the one the strongest link knows."""
    c = p["connection"]
    if p["tier"] == "direct":
        n = {who: int(m.group(1)) if (m := re.search(who + r" \((\d+)", c)) else 0 for who in SENDER}
        return max(n, key=lambda who: n[who])
    first = c.split(";")[0]
    if "Michael" in first:
        return "Michael"
    return "Dirk" if "Dirk" in first else "Michael"


def works(p, cache):
    """'your paper "Title" (2018)' for at most two papers, with full titles where they can be found."""
    titles = {link: lookup(link, cache) for link in p["links"]}
    out, kinds = [], set()
    for item in p["papers"][:2]:
        m = re.match(r"(\S+) \((\d{4}|n\.d\.)\): (.*)", item)
        year, short = m.group(2), m.group(3).rstrip(".")
        full, kind = None, "paper"
        for link, title in titles.items():
            if title and norm(title).startswith(norm(short)[:40]):
                full, kind = title.rstrip("."), ("OSF project" if "osf.io" in link else "paper")
                break
        if full is None:
            full = short if len(short) < 95 else short[: short.rfind(" ")] + " …"
            kind = "OSF project" if re.fullmatch(r"[a-z0-9]{5}", m.group(1)) else "paper"
        out.append(f"“{full}”" + (f" ({year})" if year[0].isdigit() else ""))
        kinds.add(kind)
    noun = kinds.pop() if len(kinds) == 1 else "work"
    if len(out) == 1:
        return f"your {noun} {out[0]}"
    plural = {"paper": "papers", "OSF project": "OSF projects", "work": "work"}[noun]
    return f"your {plural} {out[0]} and {out[1]}"


def main():
    template = (HERE / "letter_template.txt").read_text(encoding="utf-8")
    subject, body = template.split("\n", 1)
    subject = subject.removeprefix("Subject: ").strip()
    body = body.lstrip("\n")
    cache_file = HERE / "titles.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.is_file() else {}

    rows, letters = [], []
    for p in people():
        parts = p["name"].split()
        sender = sender_of(p)
        request = next((t for key, t in REQUESTS.items() if p["request_type"].startswith(key)), None)
        if request is None:
            raise SystemExit(f"{p['name']}: no paragraph for the request '{p['request_type']}'")
        fields = {
            "salutation": f"Dear {parts[0]}," if p["tier"] in ("direct", "team") else f"Dear Dr. {parts[-1]},",
            "opening": "I hope you are well. " if p["tier"] == "direct" else "",
            "partner": PARTNER[sender],
            "work": works(p, cache),
            "request": request,
            "sender": SENDER[sender],
        }
        letter = body.format(**fields)
        check = []
        if not p["email"]:
            check.append("no address")
        if "name match" in p["connection"]:
            check.append("name match: check that this is the right person")
        if p["contacted_before"]:
            check.append("contacted before: " + p["contacted_before"])
        converted = sorted({f.name for item in p["papers"] for f in (HERE.parent / "studies").iterdir()
                            if f.name.startswith(norm(item.split(" ")[0]) + "_")})
        if converted:
            check.append("already converted: studies/" + ", studies/".join(converted) + " (adapt the request)")
        if p["tier"] == "via":
            check.append("check the salutation (title, family name)")
        rows.append({
            "priority": p["priority"], "connection_type": p["tier"], "name": p["name"],
            "email": p["email"], "other_emails": p["other_emails"], "institution": p["institution"],
            "signed_by": SENDER[sender], **fields, "subject": subject, "body": letter,
            "check": "; ".join(check), "connection": p["connection"], "request_type": p["request_type"],
        })
        letters.append(f"## {p['name']}\n\nTo: {p['email'] or '(no address)'}  \nSubject: {subject}  \n"
                       f"Signed by: {SENDER[sender]}" + (f"  \n**Check:** {'; '.join(check)}" if check else "")
                       + "\n\n" + letter.strip() + "\n")

    cache_file.write_text(json.dumps(cache, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    with open(HERE / "recipients.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (HERE / "letters.md").write_text(
        f"# Letters to the shortlist ({len(rows)} people)\n\nGenerated by `make_letters.py`; do not edit here.\n\n"
        + "\n---\n\n".join(letters), encoding="utf-8")
    missing = sum(not r["email"] for r in rows)
    print(f"{len(rows)} letters ({len(rows) - missing} with an address) → recipients.csv, letters.md")


if __name__ == "__main__":
    main()
