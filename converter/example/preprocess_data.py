#!/usr/bin/env python3
"""Worked example: convert the fictional study in original_data/ to Trace-101.

Step 1 reads the raw files and writes the converter's tables into tables/.
Step 2 runs the converter, which writes processed_data/study.json.

Copy csv_to_study.py next to this script (in the example it is found in the
folder above). Run from anywhere:  python3 preprocess_data.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from csv_to_study import convert  # noqa: E402

RAW = os.path.join(HERE, "original_data")
TABLES = os.path.join(HERE, "tables")


def read(name):
    with open(os.path.join(RAW, name), newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, header, rows):
    os.makedirs(TABLES, exist_ok=True)
    with open(os.path.join(TABLES, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


choices = read("choices.csv")
acquisitions = read("acquisitions.csv")
problems = read("problems.csv")

# ---- study.csv: one line per field of study_info
write("study.csv", ["field", "value"], [
    ["study_id", "example2026_gambles"],
    ["title", "A fictional Mouselab study (example for the Trace-101 converter)"],
    ["citation", "Example, A. (2026). A fictional Mouselab study. Not a real study."],
    ["description", "Participants chose between two gambles whose outcomes and probabilities "
                    "were hidden in boxes that opened on mouse-over."],
    ["task_domain", "risky_choice"],
    ["task_structure", "grid"],
    ["methods", "information_board; response_time"],
    ["source_tool", "MouselabWEB"],
    ["license", "CC-BY-NC-SA-4.0"],
    ["source_license", "NA"],
    ["data_url", "NA"],
    ["sharing_status", "private_archived"],
    ["ethics_statement", "NA"],
    ["timing", "timestamped"],
    ["time_zero", "onset of the board"],
    ["time_zero_basis", "documented"],
    ["acquisition.granularity", "visit"],
    ["acquisition.information_board.aoi_definition", "four boxes defined by MouselabWEB"],
    ["trace_completeness", "full"],
    ["rt_definition", "click on a choice button"],
    ["task", "choose the gamble you prefer"],
])

# ---- options.csv and areas.csv: one display per gamble problem
options, areas = [], []
for p in problems:
    d = "problem_" + p["problem"]
    for g in ("a", "b"):
        outcome, prob = p[g + "_outcome"], p[g + "_probability"]
        options.append([d, g, "Gamble " + g.upper(), "gamble",
                        f"{outcome} with p = {prob}, otherwise 0", outcome, prob])
        # row 1 = outcomes, row 2 = probabilities; column 1 = gamble A, 2 = gamble B
        col = 1 if g == "a" else 2
        areas.append([d, g + ".outcome", g.upper() + "o", "cell", g, "outcome", outcome, 1, col])
        areas.append([d, g + ".probability", g.upper() + "p", "cell", g, "probability", prob, 2, col])
write("options.csv", ["display", "option_id", "label", "role", "description",
                      "value.outcome", "value.probability"], options)
write("areas.csv", ["display", "area_id", "label", "role", "option_id", "attribute_id",
                    "value", "row", "column"], areas)
write("attributes.csv", ["attribute_id", "role", "unit", "higher_is_better", "observability"], [
    ["outcome", "outcome", "points", "true", "displayed"],
    ["probability", "probability", "probability", "NA", "displayed"],
])

# ---- participants.csv
seen = {}
for c in choices:
    seen.setdefault(c["subj"], c)
write("participants.csv", ["participant", "age_years", "gender", "is_excluded", "exclusion_reason"], [
    [s, c["age"], {"f": "female", "m": "male"}.get(c["sex"], "NA"),
     "true" if c["excluded"] == "1" else "false",
     "failed the attention check" if c["excluded"] == "1" else ""]
    for s, c in seen.items()])

# ---- trials.csv
write("trials.csv", ["participant", "trial", "trial_order", "display", "stimulus_id",
                     "choice_option", "response", "rt_ms"], [
    [c["subj"], c["trial"], c["trial"], "problem_" + c["problem"], c["problem"],
     c["choice"].lower(), c["choice"], c["rt"]]
    for c in choices])

# ---- events.csv: one opening of a box = one aoi_visit
box = {"Ao": "a.outcome", "Ap": "a.probability", "Bo": "b.outcome", "Bp": "b.probability"}
write("events.csv", ["participant", "trial", "event_type", "source_method", "onset_ms",
                     "duration_ms", "area_id", "aoi_label"], [
    [a["subj"], a["trial"], "aoi_visit", "information_board", a["onset"], a["duration"],
     box[a["box"]], a["box"]]
    for a in acquisitions])

# ---- step 2: the converter writes processed_data/study.json
convert(TABLES, os.path.join(HERE, "processed_data", "study.json"))
