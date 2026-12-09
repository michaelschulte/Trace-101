#!/usr/bin/env python3
"""Convert a folder of simple CSV tables into a Trace-101 study.json.

Usage:
    python3 csv_to_study.py TABLES_FOLDER OUTPUT_JSON [--schema path/to/study.schema.json]

or from your own Python script:
    from csv_to_study import convert
    convert("tables", "processed_data/study.json")

The tables (UTF-8 CSV with a header row; see converter/README.md):
    study.csv         required  two columns, field and value: the study information
    trials.csv        required  one row per trial: who, which display, the response
    participants.csv  optional  one row per participant: demography, exclusions
    options.csv       optional  one row per option of a display
    areas.csv         optional  one row per area of a display (boxes, AOIs, buttons)
    attributes.csv    optional  one row per attribute (outcome, probability, ...)
    events.csv        optional  one row per process event (visits, fixations, clicks)

Cells: an empty cell leaves a field out; NA writes null (unknown). Columns with a
prefix (factor., source., payload., value., other., measure., choice_payload.,
acquisition.) go into the matching object of the standard; numbers and
true/false in these columns are typed automatically. A column the converter does
not know stops the conversion, so that nothing is lost silently.

Python 3.8 or later, standard library only. If the package jsonschema is
installed and the schema is found, the result is validated against it.
The R version, csv_to_study.R, writes the same file.
"""
import csv
import json
import os
import re
import sys

SCHEMA_VERSION = "0.4.1"
NULL_TOKENS = {"NA", "null"}
TRUE = {"true", "TRUE", "True", "1", "yes"}
FALSE = {"false", "FALSE", "False", "0", "no"}
INT_RE = re.compile(r"^-?\d+$")
NUM_RE = re.compile(r"^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")


class ConversionError(Exception):
    pass


# ------------------------------------------------------------------ cells
def auto(value):
    """Typed value of a free (prefixed) column: number, boolean, string or None."""
    if value == "" or value in NULL_TOKENS:
        return None
    if INT_RE.match(value):
        return int(value)
    if NUM_RE.match(value):
        return float(value)
    if value in ("true", "TRUE", "True"):
        return True
    if value in ("false", "FALSE", "False"):
        return False
    return value


def num(value, where):
    if value in NULL_TOKENS:
        return None
    if INT_RE.match(value):
        return int(value)
    if NUM_RE.match(value):
        return float(value)
    raise ConversionError(f"{where}: '{value}' is not a number")


def integer(value, where):
    v = num(value, where)
    if v is not None and not isinstance(v, int):
        if float(v).is_integer():
            return int(v)
        raise ConversionError(f"{where}: '{value}' is not a whole number")
    return v


def boolean(value, where):
    if value in NULL_TOKENS:
        return None
    if value in TRUE:
        return True
    if value in FALSE:
        return False
    raise ConversionError(f"{where}: '{value}' is not true or false")


def text(value, where):
    return None if value in NULL_TOKENS else value


def number_or_text(value, where):
    """accuracy, response, outcome: a number where it is one, else the text."""
    return auto(value)


def put(obj, key, row, column, kind, where):
    """Copy row[column] into obj[key] if the cell is not empty."""
    value = row.get(column, "")
    if value == "":
        return
    obj[key] = kind(value, f"{where}, column {column}")


# ------------------------------------------------------------------ tables
def read_table(folder, name, required=False):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        if required:
            raise ConversionError(f"{name} is missing in {folder}")
        return None
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = [h.strip() for h in (reader.fieldnames or [])]
        rows = []
        for row in reader:
            rows.append({k.strip(): (v or "").strip() for k, v in row.items() if k is not None})
    return header, rows


def check_columns(name, header, known, prefixes):
    unknown = [h for h in header if h not in known and not any(h.startswith(p) for p in prefixes)]
    if unknown:
        raise ConversionError(
            f"{name}: unknown column(s) {', '.join(unknown)}. Known columns: {', '.join(sorted(known))}; "
            f"free columns start with {', '.join(prefixes)}")


def prefixed(row, prefix):
    out = {}
    for k, v in row.items():
        if k.startswith(prefix) and len(k) > len(prefix):
            out[k[len(prefix):]] = auto(v)
    return out


# ------------------------------------------------------------------ study.csv
STUDY_TEXT = ["study_id", "title", "citation", "doi_or_url", "description", "task_domain", "task_structure",
              "license", "sharing_status", "ethics_statement", "contact", "timing", "time_zero",
              "time_zero_basis", "source_tool", "data_url", "source_license", "missing_data", "note"]
STUDY_LIST = ["methods", "keywords"]
STUDY_REQUIRED = ["study_id", "citation", "task_domain", "task_structure", "methods", "license",
                  "source_license", "sharing_status", "ethics_statement", "time_zero"]
STUDY_NULLABLE = {"ethics_statement", "data_url", "source_license", "missing_data", "note"}
# study.csv only: defaults for all trials
STUDY_DEFAULTS = ["trial_order_basis", "trace_completeness", "rt_definition", "task"]


def study_info(folder):
    header, rows = read_table(folder, "study.csv", required=True)
    if header[:2] != ["field", "value"]:
        raise ConversionError("study.csv: the header must be field,value")
    info, defaults, acquisition = {}, {}, {}
    for n, row in enumerate(rows, start=2):
        field, value = row["field"], row["value"]
        where = f"study.csv line {n}"
        if not field:
            continue
        if field in STUDY_TEXT:
            if value in NULL_TOKENS:
                if field not in STUDY_NULLABLE:
                    raise ConversionError(f"{where}: {field} cannot be NA")
                info[field] = None
            elif value != "":
                info[field] = value
        elif field in STUDY_LIST:
            info[field] = [v.strip() for v in value.split(";") if v.strip()]
        elif field in STUDY_DEFAULTS:
            if value != "":
                defaults[field] = value
        elif field.startswith("acquisition."):
            parts = field.split(".")[1:]
            if len(parts) == 1:  # acquisition.granularity
                acquisition[parts[0]] = auto(value)
            elif len(parts) == 2:  # acquisition.eye_tracking.device
                acquisition.setdefault(parts[0], {})[parts[1]] = auto(value)
            else:
                raise ConversionError(f"{where}: {field} has too many parts (acquisition.method.key)")
        else:
            raise ConversionError(f"{where}: unknown field {field}. Known: "
                                  f"{', '.join(STUDY_TEXT + STUDY_LIST + STUDY_DEFAULTS)}, acquisition.*")
    missing = [f for f in STUDY_REQUIRED if f not in info]
    if missing:
        raise ConversionError(f"study.csv: required field(s) missing: {', '.join(missing)} "
                              "(write NA where the value is unknown and the field allows it)")
    if acquisition:
        info["acquisition"] = acquisition
    return info, defaults


# ------------------------------------------------------------------ displays
OPTION_COLS = {"display", "option_id", "label", "role", "description", "position_known"}
AREA_COLS = {"display", "area_id", "label", "role", "option_id", "attribute_id", "text", "value",
             "description", "image_ref", "file_name", "cover_text", "visibility", "availability",
             "row", "column", "x_px", "y_px", "width_px", "height_px", "x_norm", "y_norm",
             "width_norm", "height_norm", "anchor", "slot", "decode_provenance"}
ATTRIBUTE_COLS = {"attribute_id", "label", "role", "scale", "unit", "higher_is_better", "observability"}


def displays(folder):
    """display id -> {"options": [...], "areas": [...], "attribute_ids": [...]}, and attributes by id."""
    out = {}

    def display(d):
        return out.setdefault(d, {"options": [], "areas": [], "attribute_ids": []})

    def note_attribute(d, a):
        if a and a not in display(d)["attribute_ids"]:
            display(d)["attribute_ids"].append(a)

    attributes = {}
    table = read_table(folder, "attributes.csv")
    if table:
        header, rows = table
        check_columns("attributes.csv", header, ATTRIBUTE_COLS, [])
        for n, row in enumerate(rows, start=2):
            w = f"attributes.csv line {n}"
            if not row.get("attribute_id"):
                raise ConversionError(f"{w}: attribute_id is empty")
            a = {"attribute_id": row["attribute_id"]}
            for col in ("label", "role", "scale", "unit", "observability"):
                put(a, col, row, col, text, w)
            put(a, "higher_is_better", row, "higher_is_better", boolean, w)
            attributes[row["attribute_id"]] = a

    table = read_table(folder, "options.csv")
    if table:
        header, rows = table
        check_columns("options.csv", header, OPTION_COLS, ["value."])
        for n, row in enumerate(rows, start=2):
            w = f"options.csv line {n}"
            if not row.get("display") or not row.get("option_id"):
                raise ConversionError(f"{w}: display and option_id are required")
            o = {"option_id": row["option_id"]}
            for col in ("label", "role", "description"):
                put(o, col, row, col, text, w)
            put(o, "position_known", row, "position_known", boolean, w)
            values = prefixed(row, "value.")
            if values:
                o["values"] = values
                for a in values:
                    note_attribute(row["display"], a)
            if any(x["option_id"] == o["option_id"] for x in display(row["display"])["options"]):
                raise ConversionError(f"{w}: option {o['option_id']} appears twice in display {row['display']}")
            display(row["display"])["options"].append(o)

    table = read_table(folder, "areas.csv")
    if table:
        header, rows = table
        check_columns("areas.csv", header, AREA_COLS, ["content."])
        for n, row in enumerate(rows, start=2):
            w = f"areas.csv line {n}"
            if not row.get("display") or not row.get("area_id"):
                raise ConversionError(f"{w}: display and area_id are required")
            a = {"area_id": row["area_id"]}
            for col in ("label", "role", "option_id", "attribute_id", "visibility", "availability",
                        "decode_provenance"):
                put(a, col, row, col, text, w)
            content = {}
            put(content, "text", row, "text", text, w)
            put(content, "value_numeric", row, "value", num, w)
            for col in ("description", "image_ref", "file_name", "cover_text"):
                put(content, col, row, col, text, w)
            content.update({k: v for k, v in prefixed(row, "content.").items() if v is not None})
            if content:
                a["content"] = content
            position = {}
            for col in ("row", "column"):
                put(position, col, row, col, integer, w)
            for col in ("x_px", "y_px", "width_px", "height_px", "x_norm", "y_norm", "width_norm", "height_norm"):
                put(position, col, row, col, num, w)
            for col in ("anchor", "slot"):
                put(position, col, row, col, text, w)
            if position:
                a["position"] = position
            d = display(row["display"])
            if any(x["area_id"] == a["area_id"] for x in d["areas"]):
                raise ConversionError(f"{w}: area {a['area_id']} appears twice in display {row['display']}")
            if a.get("option_id") and not any(o["option_id"] == a["option_id"] for o in d["options"]):
                raise ConversionError(f"{w}: option {a['option_id']} is not in options.csv for display {row['display']}")
            note_attribute(row["display"], a.get("attribute_id"))
            d["areas"].append(a)

    for d in out.values():
        for a in d["attribute_ids"]:
            attributes.setdefault(a, {"attribute_id": a})
    return out, attributes


def display_content(d, attributes):
    content = {}
    if d["options"]:
        content["options"] = d["options"]
    if d["attribute_ids"]:
        content["attributes"] = [attributes[a] for a in d["attribute_ids"]]
    if d["areas"]:
        content["areas"] = d["areas"]
    return content


# ------------------------------------------------------------------ participants
PARTICIPANT_COLS = {"participant", "experiment_id", "group_id", "group_role", "age_years", "gender",
                    "education", "country", "language", "counterbalancing", "is_excluded",
                    "exclusion_reason", "note"}


def participant_table(folder):
    table = read_table(folder, "participants.csv")
    if not table:
        return {}
    header, rows = table
    check_columns("participants.csv", header, PARTICIPANT_COLS, ["other.", "source.", "demography."])
    out = {}
    for n, row in enumerate(rows, start=2):
        w = f"participants.csv line {n}"
        if not row.get("participant"):
            raise ConversionError(f"{w}: participant is empty")
        if row["participant"] in out:
            raise ConversionError(f"{w}: participant {row['participant']} appears twice")
        out[row["participant"]] = (row, w)
    return out


def participant_object(pid, source_id, row, w):
    p = {"participant_id": pid}
    if row is None:
        p.update({"source_participant_id": source_id, "is_excluded": False})
        return p
    for col in ("experiment_id", "group_id", "group_role"):
        put(p, col, row, col, text, w)
    demography = {}
    put(demography, "age_years", row, "age_years", num, w)
    for col in ("gender", "education", "country", "language"):
        put(demography, col, row, col, text, w)
    demography.update(prefixed(row, "demography."))
    if demography:
        p["demography"] = demography
    other = prefixed(row, "other.")
    if other:
        p["other"] = other
    if row.get("counterbalancing", "") != "":
        p["counterbalancing"] = {"assignment": text(row["counterbalancing"], w)}
    p["is_excluded"] = boolean(row["is_excluded"], w) if row.get("is_excluded", "") != "" else False
    if p["is_excluded"] is None:
        raise ConversionError(f"{w}: is_excluded must be true or false")
    put(p, "exclusion_reason", row, "exclusion_reason", text, w)
    p["source_participant_id"] = source_id
    put(p, "note", row, "note", text, w)
    source = prefixed(row, "source.")
    if source:
        p["source"] = source
    return p


# ------------------------------------------------------------------ events
EVENT_COLS = {"participant", "session", "trial", "event_type", "onset_ms", "duration_ms", "offset_ms",
              "area_id", "option_id", "attribute_id", "aoi_label", "source_method", "screen_id",
              "value_raw", "value_numeric", "x_px", "y_px", "x_norm", "y_norm", "pupil", "text",
              "quality_flag", "is_onset_imputed", "is_order_imputed", "decode_provenance"}


def event_table(folder):
    table = read_table(folder, "events.csv")
    if not table:
        return {}
    header, rows = table
    check_columns("events.csv", header, EVENT_COLS, ["payload."])
    out = {}
    for n, row in enumerate(rows, start=2):
        w = f"events.csv line {n}"
        for col in ("participant", "trial", "event_type"):
            if not row.get(col):
                raise ConversionError(f"{w}: {col} is empty")
        # without a session column, events match the trial in any session
        key = (row["participant"], row["session"] if "session" in header else None, row["trial"])
        out.setdefault(key, []).append((row, w))
    return out


def event_object(index, row, w, areas):
    e = {"event_index": index, "event_type": row["event_type"]}
    for col in ("source_method", "screen_id"):
        put(e, col, row, col, text, w)
    e["onset_ms"] = num(row["onset_ms"], f"{w}, column onset_ms") if row.get("onset_ms", "") != "" else None
    put(e, "is_onset_imputed", row, "is_onset_imputed", boolean, w)
    put(e, "is_order_imputed", row, "is_order_imputed", boolean, w)
    for col in ("duration_ms", "offset_ms"):
        put(e, col, row, col, num, w)
    area = None
    if row.get("area_id", "") not in ("", "NA", "null"):
        area = areas.get(row["area_id"])
        if area is None:
            raise ConversionError(f"{w}: area {row['area_id']} is not an area of the trial's display")
        e["area_id"] = row["area_id"]
    elif row.get("area_id") in NULL_TOKENS:
        e["area_id"] = None
    put(e, "aoi_label", row, "aoi_label", text, w)
    # option and attribute: from the cell, otherwise from the area
    for col in ("option_id", "attribute_id"):
        if row.get(col, "") != "":
            e[col] = text(row[col], w)
        elif area is not None and area.get(col):
            e[col] = area[col]
    put(e, "decode_provenance", row, "decode_provenance", text, w)
    for col in ("x_px", "y_px", "x_norm", "y_norm", "pupil"):
        put(e, col, row, col, num, w)
    put(e, "value_raw", row, "value_raw", text, w)
    put(e, "value_numeric", row, "value_numeric", num, w)
    put(e, "text", row, "text", text, w)
    put(e, "quality_flag", row, "quality_flag", text, w)
    payload = prefixed(row, "payload.")
    if payload:
        e["payload"] = payload
    return e


# ------------------------------------------------------------------ trials
TRIAL_COLS = {"participant", "session", "trial", "trial_order", "trial_order_basis", "block_id", "condition",
              "display", "stimulus_id", "layout_variant", "task", "choice_option", "response",
              "response_type", "rt_ms", "rt_definition", "accuracy", "correct_option", "correct_response",
              "confidence", "outcome_value", "choice_quality_flag", "is_invalid", "invalid_reason",
              "trace_completeness", "timing", "note"}


def choice_object(row, w, defaults, display_options):
    c = {}
    if row.get("choice_option", "") != "":
        c["option_id"] = text(row["choice_option"], w)
        if c["option_id"] is not None and display_options is not None and c["option_id"] not in display_options:
            raise ConversionError(f"{w}: choice_option {c['option_id']} is not an option of display {row.get('display')}")
    put(c, "response", row, "response", number_or_text, w)
    rtype = row.get("response_type", "")
    if rtype == "":
        if "option_id" in c and c["option_id"] is not None:
            rtype = "option"
        elif c.get("response") is not None:
            rtype = "unknown_kind"
        else:
            rtype = "none"
    if rtype == "unknown_kind":
        raise ConversionError(f"{w}: give response_type (option, rating, numeric, free_text, sequence, none, unknown)")
    c["response_type"] = rtype
    put(c, "rt_ms", row, "rt_ms", num, w)
    if row.get("rt_definition", "") != "":
        c["rt_definition"] = row["rt_definition"]
    elif "rt_definition" in defaults and "rt_ms" in c:
        c["rt_definition"] = defaults["rt_definition"]
    put(c, "accuracy", row, "accuracy", number_or_text, w)
    if isinstance(c.get("accuracy"), str):
        c["accuracy"] = boolean(c["accuracy"], f"{w}, column accuracy")
    put(c, "correct_option_id", row, "correct_option", text, w)
    put(c, "correct_response", row, "correct_response", number_or_text, w)
    put(c, "confidence", row, "confidence", num, w)
    put(c, "outcome_value", row, "outcome_value", number_or_text, w)
    put(c, "quality_flag", row, "choice_quality_flag", text, w)
    if "option_id" in c:
        c["decode_provenance"] = "source"
    payload = prefixed(row, "choice_payload.")
    if payload:
        c["payload"] = payload
    return c


def convert(tables, output, schema=None):
    """Read the tables in folder `tables` and write `output` (study.json). Returns the document."""
    info, defaults = study_info(tables)
    disp, attributes = displays(tables)
    people = participant_table(tables)
    events = event_table(tables)
    header, rows = read_table(tables, "trials.csv", required=True)
    check_columns("trials.csv", header, TRIAL_COLS, ["factor.", "source.", "measure.", "choice_payload."])
    if not rows:
        raise ConversionError("trials.csv has no rows")

    # participants in order of first appearance in trials.csv, sessions likewise
    order, sessions, trials_of = [], {}, {}
    for n, row in enumerate(rows, start=2):
        w = f"trials.csv line {n}"
        if not row.get("participant") or not row.get("trial"):
            raise ConversionError(f"{w}: participant and trial are required")
        p, s = row["participant"], row.get("session", "")
        if p not in sessions:
            order.append(p)
            sessions[p] = []
        if s not in sessions[p]:
            sessions[p].append(s)
        trials_of.setdefault((p, s), []).append((row, w))
    unknown = [p for p in people if p not in sessions]
    if unknown:
        raise ConversionError(f"participants.csv: participant(s) without trials: {', '.join(unknown[:5])}")

    # displays shared by several trials become layouts
    used = {}
    for row in rows:
        if row.get("display"):
            if row["display"] not in disp:
                raise ConversionError(f"trials.csv: display {row['display']} is not in options.csv or areas.csv")
            used[row["display"]] = used.get(row["display"], 0) + 1
    layouts = [dict({"layout_id": d}, **display_content(disp[d], attributes)) for d in disp if used.get(d, 0) > 1]

    # trial_order: column, else position in the participant's rows (all sessions)
    orders, rows_of = {}, {}
    for row, w in ((r, f"trials.csv line {n}") for n, r in enumerate(rows, start=2)):
        rows_of.setdefault(row["participant"], []).append((row, w))
    for items in rows_of.values():
        for i, (row, w) in enumerate(items, start=1):
            orders[id(row)] = integer(row["trial_order"], f"{w}, column trial_order") \
                if row.get("trial_order", "") != "" else i
    width = max(3, len(str(max(o for o in orders.values() if o is not None))))
    basis_default = defaults.get("trial_order_basis",
                                 "presentation" if "trial_order" in header else "source_index")
    pwidth = max(3, len(str(len(order))))

    used_events = set()
    participants, n_trials = [], 0
    for pi, p in enumerate(order, start=1):
        row_p, wp = people.get(p, (None, None))
        po = participant_object(f"P{pi:0{pwidth}d}", p, row_p, wp)
        po["sessions"] = []
        seen_ids = set()  # trial_id is unique within the participant
        for si, s in enumerate(sessions[p], start=1):
            so = {"session_id": f"S{si}"}
            if s:
                so["source_session"] = s  # removed below: kept only to report problems
            trials = []
            for row, w in sorted(trials_of[(p, s)], key=lambda x: (orders[id(x[0])] is None, orders[id(x[0])] or 0)):
                t_order = orders[id(row)]
                tid = f"T{t_order:0{width}d}" if t_order is not None else f"T{len(trials) + 1:0{width}d}"
                if tid in seen_ids:
                    raise ConversionError(f"{w}: trial_order {t_order} appears twice for participant {p}")
                seen_ids.add(tid)
                t = {"trial_id": tid, "source_trial_id": row["trial"], "trial_order": t_order,
                     "trial_order_basis": row.get("trial_order_basis") or basis_default}
                put(t, "block_id", row, "block_id", text, w)
                put(t, "condition", row, "condition", text, w)
                factors = prefixed(row, "factor.")
                if factors:
                    t["factors"] = factors
                if row.get("timing"):
                    t["timing"] = row["timing"]
                t["is_invalid_trial"] = boolean(row["is_invalid"], w) if row.get("is_invalid", "") != "" else False
                put(t, "invalid_reason", row, "invalid_reason", text, w)
                tc = row.get("trace_completeness") or defaults.get("trace_completeness")
                if tc:
                    t["trace_completeness"] = tc
                # display
                d = {}
                areas, options = {}, None
                if row.get("display"):
                    content = display_content(disp[row["display"]], attributes)
                    if used[row["display"]] > 1:
                        d["layout_id"] = row["display"]
                    else:
                        d.update(content)
                    areas = {a["area_id"]: a for a in content.get("areas", [])}
                    options = {o["option_id"] for o in content.get("options", [])}
                put(d, "layout_variant", row, "layout_variant", text, w)
                task = row.get("task") or defaults.get("task")
                if task:
                    d["task"] = task
                put(d, "stimulus_id", row, "stimulus_id", text, w)
                t["display"] = d
                # trace
                choice = choice_object(row, w, defaults, options)
                key = (p, s, row["trial"])
                if key not in events and (p, None, row["trial"]) in events:
                    key = (p, None, row["trial"])
                trace = []
                for i, (erow, ew) in enumerate(events.get(key, []), start=1):
                    trace.append(event_object(i, erow, ew, areas))
                used_events.add(key)
                n_choice = sum(e["event_type"] == "choice" for e in trace)
                if n_choice > 1:
                    raise ConversionError(f"{w}: events.csv has {n_choice} choice events for this trial (at most 1)")
                if n_choice == 0 and choice["response_type"] not in ("none", "unknown"):
                    e = {"event_index": len(trace) + 1, "event_type": "choice",
                         "onset_ms": choice.get("rt_ms")}
                    if choice.get("option_id") is not None:
                        e["option_id"] = choice["option_id"]
                    if choice.get("response") is not None:
                        e["value_raw"] = str(choice["response"]) if not isinstance(choice["response"], bool) \
                            else str(choice["response"]).lower()
                    trace.append(e)
                t["trace"] = trace
                measures = prefixed(row, "measure.")
                if measures:
                    t["process_summary"] = {"provenance": "source", "measures": measures}
                t["choice"] = choice
                put(t, "note", row, "note", text, w)
                source = prefixed(row, "source.")
                if source:
                    t["source"] = source
                trials.append(t)
            so.pop("source_session", None)
            so["trials"] = trials
            n_trials += len(trials)
            po["sessions"].append(so)
        participants.append(po)

    orphans = [k for k in events if k not in used_events]
    if orphans:
        p, s, t = orphans[0]
        session = f", session {s}" if s else ""
        raise ConversionError(f"events.csv: {len(orphans)} trial(s) not in trials.csv, for example "
                              f"participant {p}{session}, trial {t}")

    info["n_participants"] = len(participants)
    info["n_trials"] = n_trials
    keys = ["study_id", "title", "citation", "doi_or_url", "description", "task_domain", "task_structure",
            "methods", "source_tool", "n_participants", "n_trials", "license", "source_license", "data_url",
            "sharing_status", "ethics_statement", "contact", "timing", "time_zero", "time_zero_basis",
            "acquisition", "keywords", "missing_data", "note"]
    info = {k: info[k] for k in keys if k in info}
    study = {"schema_version": SCHEMA_VERSION, "study_info": info}
    if layouts:
        study["layouts"] = layouts
    study["participants"] = participants

    validate(study, schema)
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(study, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {output}: {len(participants)} participants, {n_trials} trials, "
          f"{sum(len(v) for v in events.values())} process events")
    return study


def validate(study, schema):
    """Validate against the schema if jsonschema is installed and the schema is found."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [schema] if schema else [os.path.join(here, "study.schema.json"),
                                          os.path.join(here, "..", "site", "schema", "study.schema.json")]
    path = next((c for c in candidates if c and os.path.isfile(c)), None)
    try:
        import jsonschema
    except ImportError:
        print("note: jsonschema is not installed, so the result was not checked against the schema. "
              "Run tools/check_study.py, or: pip install jsonschema")
        return
    if path is None:
        print("note: study.schema.json not found; give it with --schema to check the result")
        return
    with open(path, encoding="utf-8") as f:
        validator = jsonschema.Draft202012Validator(json.load(f))
    errors = sorted(validator.iter_errors(study), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [f"  {'/'.join(str(p) for p in e.absolute_path) or '(top)'}: {e.message[:200]}" for e in errors[:20]]
        raise ConversionError("the result does not validate against the schema:\n" + "\n".join(lines))
    print("the result validates against the schema")


def main(argv):
    args = [a for a in argv if not a.startswith("--schema")]
    schema = None
    for i, a in enumerate(argv):
        if a == "--schema" and i + 1 < len(argv):
            schema = argv[i + 1]
            args.remove(schema)
        elif a.startswith("--schema="):
            schema = a.split("=", 1)[1]
    if len(args) != 2:
        print(__doc__)
        return 2
    try:
        convert(args[0], args[1], schema)
    except ConversionError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
