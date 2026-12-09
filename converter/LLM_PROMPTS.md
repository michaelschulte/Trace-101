# Converting with an LLM: prompts

An AI assistant (Claude, ChatGPT, Gemini, a coding assistant in your editor)
can write most of the conversion for you. You stay responsible for the
result: read the script, run it, and check the output with
`tools/check_study.py` and the reproduction test.

**Protect the participants.** Do not upload raw participant data to an AI
service unless the consent of the participants and the rules of your
institution allow it. You rarely need to: the assistant needs the *structure*
of the files, not the data. Give it the column names, the codebook, and five
to ten rows in which you have replaced IDs and free text. Then run the
script it writes on your own computer.

Each prompt below is complete. Copy it, replace the parts in `[brackets]`,
and attach the files it names. Work through them in this order; prompt 1 or
prompt 2 is enough for the conversion itself.

---

## Prompt 1: a script that builds the converter's tables (recommended)

Attach: `converter/README.md` from the Trace-101 repository, the worked
example `converter/example/preprocess_data.py` (or `.R`), the codebook or
the description of your raw files, and a few anonymised rows of each raw
file.

```text
I am converting a process-tracing dataset to the Trace-101 format. Trace-101
provides a converter (csv_to_study.py / csv_to_study.R) that turns a set of
simple CSV tables into the final study.json. The attached README describes
these tables exactly; the attached preprocess_data script is a worked example.

Write a [Python / R] script, preprocess_data.[py / R], that
1. reads my raw files from the folder original_data/ (relative paths only),
2. writes the tables study.csv, trials.csv, participants.csv, options.csv,
   areas.csv, attributes.csv and events.csv into the folder tables/,
   using only the columns that the README lists (and its prefixed columns),
3. calls the converter as in the example, writing processed_data/study.json.

My study:
- Reference: [full reference of the article]
- Method: [e.g. eye-tracking, EyeLink 1000, 500 Hz; or MouselabWEB]
- Task: [two or three sentences: what participants saw and what they chose]
- Raw files: [file name: what one row is; repeat for every file]
- Time stamps: [unit and zero point, e.g. ms from the onset of the display]
- Exclusions by the authors: [which participants/trials, and how they are coded]

Rules:
- One row of process data in the source becomes one row of events.csv.
  Never merge, split, drop or invent rows.
- Keep the source's names for areas, options, attributes and factors, in
  lower case with underscores, unless a name reveals the correct answer or
  the response (then name it by content or position).
- Write NA for values that are unknown; leave a cell empty if the field
  does not apply.
- Flag exclusions (is_excluded, is_invalid); do not delete them.
- Do not guess. Where the meaning of a code is not documented, stop and
  list it as a question for me, and mark the place in the script with a
  comment starting with "QUESTION:".
- Comment every recoding decision.

Before writing the script, list how each raw column maps to a table column,
and ask me about everything that is unclear.
```

## Prompt 2: a script that writes `study.json` directly

For data the converter does not cover (raw gaze or cursor samples,
physiological signals, trees and networks, verbal protocols). Attach
`site/schema/study.schema.json`, the conversion rules from
`site/standard.html#rules` (save the page as PDF or text), one
`studies/*/sample.json` as an example of a converted study, and your
codebook with a few anonymised rows.

```text
I am converting a process-tracing dataset to the Trace-101 format. The
attached JSON Schema (study.schema.json, version 0.4.1) defines the target
file, study.json; the attached rules explain how to convert; the attached
sample.json shows a converted study.

Write a [Python / R] script, preprocess_data.[py / R], that reads my raw files
from original_data/ (relative paths only) and writes processed_data/study.json,
valid against the schema. Use only [the standard library / base R and
jsonlite] unless a package is really needed.

My study:
- Reference: [full reference]
- Method: [method, device, sampling rate]
- Task: [what participants saw and what they chose]
- Raw files: [file name: what one row is]
- Time stamps: [unit and zero point]
- Exclusions by the authors: [which, and how they are coded]

Follow the general rules in the description at the top of the schema and
the description of every field you fill. In particular:
- Participant IDs P001, P002, ... in order of first appearance; trial IDs
  T001, ... by presentation order; events numbered 1, 2, 3, ... per trial.
- One source row of process data = one event (or one sample row).
- Unknown = null; a field that does not apply is left out.
- Every trial with a response has exactly one event of type "choice".
- Do not add events, positions or values that are only implied by the design.
- Mark everything you inferred (decode_provenance "converter_inferred" or a
  note) and keep source variables without a field in "source".
- Do not guess the meaning of undocumented codes: ask me.

First list the mapping from raw columns to schema fields and your questions.
Write the script only after I have answered.
```

## Prompt 3: the reproduction test

Attach the README template (`studies/_template/README.md`), the description
of the reproduction test from the contribution guide, your
`preprocess_data` script, and the article (or the passages with the results).

```text
Write test_reproduction.[py / R] for my Trace-101 conversion. It must
1. compute from the RAW files in original_data/ (without using code from
   preprocess_data) and from processed_data/study.json: the number of
   participants and trials, the number of rows of process data, the
   distribution of responses, and [a process measure, e.g. the total dwell
   time per area]; print both and fail (non-zero exit) if any differ;
2. compute from study.json these results of the article and print them next
   to the published values: [result 1, location in the article, published
   value; result 2, ...]. Descriptive values are enough; no model refits.
Print a table that I can copy into the Reproduction section of the README.
```

## Prompt 4: the README

Attach `studies/_template/README.md`, your `preprocess_data` script, the
output of `test_reproduction`, and the codebook.

```text
Fill in this Trace-101 README template for my conversion. Use the script to
describe the mapping of raw variables to the Trace-101 fields, the codebook
to describe the raw files, and the test output for the Reproduction table.
Keep the structure and the headings of the template. Do not invent facts:
where you need information you do not have (licences, dates, who agreed),
leave the TODO in place and list these points at the end.
```

---

## Check what the assistant wrote

1. Read the script. Every recoding should have a comment, and there should
   be no `QUESTION:` left.
2. Run it on your own computer: `python3 preprocess_data.py` or
   `Rscript preprocess_data.R`.
3. Run `python3 tools/check_study.py path/to/your_study --pack` and solve every
   problem it reports.
4. Run the reproduction test. Raw and converted data must agree.
5. Open `processed_data/study.json` and read two or three trials yourself.
