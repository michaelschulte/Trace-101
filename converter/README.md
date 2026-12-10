# Trace-101 converter: CSV tables → `study.json`

The converter turns a few simple CSV tables into `processed_data/study.json`
in the [Trace-101 format](../site/schema/study.schema.json). You arrange your
raw data into these tables (in any language, or by hand for the small ones),
and the converter does the rest: IDs, nesting, layouts, counts, the choice
event, and the cross-checks between the tables.

It exists in two versions that write the same file:

| | Python | R |
|---|---|---|
| Script | `csv_to_study.py` | `csv_to_study.R` |
| Needs | Python 3.8+, nothing else | R 4.0+, package `jsonlite` |
| Run | `python3 csv_to_study.py tables processed_data/study.json` | `Rscript csv_to_study.R tables processed_data/study.json` |
| From a script | `from csv_to_study import convert` then `convert("tables", "processed_data/study.json")` | `source("csv_to_study.R")` then `csv_to_study("tables", "processed_data/study.json")` |
| Schema check | automatic if `jsonschema` is installed (`pip install jsonschema`) and `study.schema.json` is next to the script (or given with `--schema`) | automatic if `jsonvalidate` is installed and `study.schema.json` is next to the script |

The folder `example/` is a complete worked example: fictional raw data in
`original_data/`, a `preprocess_data.py` and a `preprocess_data.R` that build
the tables in `tables/` and call the converter, and the result in
`processed_data/study.json`.

What the converter does not cover: dense sample streams (raw gaze or cursor
samples, physiological signals), screens within a trial, structures (trees,
networks), and codes of verbal protocols. For these, add them to the JSON
in your own script after the converter has run, or write the whole
conversion yourself or with an LLM (see the
[contribution guide](https://michaelschulte.github.io/Trace-101/contribute.html)).

## General rules for all tables

- UTF-8, comma-separated, one header row. Column order does not matter.
- **Empty cell**: the field is left out. **`NA`**: the field is written as
  `null`, meaning *unknown*. (In the standard, a field that does not apply is
  left out; a field that applies but is unknown is `null`.)
- **IDs** (`participant`, `trial`, `display`, `area_id`, `option_id`, ...) are
  text. Use your source's names, in lower case where you choose them.
- **Free columns** start with a prefix and go into an object of the standard
  under the name after the prefix, for example `factor.set_size` →
  `factors.set_size`. In free columns, numbers become numbers, `true`/`false`
  become booleans, empty and `NA` become `null`.
- **Unknown columns stop the conversion** with a message that lists the known
  ones. This is deliberate: nothing is dropped silently.
- **Booleans**: `true`/`false` (also `1`/`0`, `yes`/`no`).

## The tables

### `study.csv` (required)

Two columns, `field` and `value`, one line per field. These fill
`study_info`; see the [schema](../site/schema/study.schema.json) for the
meaning and the allowed values of each.

| field | required | notes |
|---|---|---|
| `study_id` | yes | `authorYEAR_keyword`, the same as the folder name |
| `citation` | yes | full reference of the original study |
| `task_domain` | yes | e.g. `risky_choice`, `consumer_choice`, `perceptual_choice` |
| `task_structure` | yes | `grid`, `option_set`, `payoff_matrix`, `perceptual`, `categorization`, `sequence_tree`, `network`, `sampling`, `other` |
| `methods` | yes | separated by `;`: `eye_tracking; response_time` |
| `license` | yes | `CC-BY-NC-SA-4.0` |
| `source_license` | yes | licence of the raw data, e.g. `CC-BY-4.0`; `NA` if none is stated |
| `sharing_status` | yes | `public`, `on_request`, `private_archived` |
| `ethics_statement` | yes | one or two sentences; `NA` if the study reports nothing |
| `time_zero` | yes | what `onset_ms = 0` means, e.g. `onset of the board` |
| `time_zero_basis` | recommended | `documented` or `assumed` |
| `timing` | recommended | `timestamped`, `duration_only`, `sequence_only`, `none` |
| `title`, `doi_or_url`, `description`, `source_tool`, `data_url`, `contact`, `missing_data`, `note` | no | |
| `keywords` | no | separated by `;` |
| `acquisition.granularity` | recommended | `visit`, `fixation`, `sample`, `bin`, `window` |
| `acquisition.<method>.<key>` | no | e.g. `acquisition.eye_tracking.sampling_rate_hz` = `500` |
| `trial_order_basis` | no | default for all trials: `presentation`, `block_presentation`, `source_index`, `unknown` (default: `presentation` if `trials.csv` has `trial_order`, else `source_index`) |
| `trace_completeness` | no | default for all trials: `full`, `partial`, `aggregate_only`, `none` |
| `rt_definition` | no | default for all trials, e.g. `click on a choice button` |
| `task` | no | default for all trials: what participants were asked to do |

`n_participants`, `n_trials` and `schema_version` are filled in by the converter.

### `trials.csv` (required)

One row per trial. Participants are numbered `P001`, `P002`, ... in the order
in which they first appear here; sessions `S1`, `S2`, ... likewise; trials
`T001`, ... by `trial_order`.

| column | meaning |
|---|---|
| `participant` | your participant ID (required). It is kept as `source_participant_id`: never use names, e-mail addresses or platform IDs |
| `trial` | your trial ID or number (required), kept as `source_trial_id`; events are matched on it |
| `session` | your session label, if there are several sessions |
| `trial_order` | position in the participant's sequence (whole number). If missing: the order of the rows |
| `trial_order_basis` | overrides the default from `study.csv` |
| `display` | the display shown (an ID from `options.csv`/`areas.csv`) |
| `stimulus_id` | ID of the stimulus or problem, the same across participants |
| `layout_variant` | counterbalanced arrangement, as coded in the source |
| `task` | overrides the default from `study.csv` |
| `block_id`, `condition` | as coded in the source |
| `choice_option` | the chosen option (an `option_id` of the display) |
| `response` | the response as recorded in the source (code, label, number) |
| `response_type` | `option`, `rating`, `numeric`, `free_text`, `sequence`, `none`, `unknown`. If empty: `option` when `choice_option` is given, `none` when there is no response |
| `rt_ms` | time of the final response from time zero |
| `rt_definition` | overrides the default from `study.csv` |
| `accuracy` | `true`/`false` or a score |
| `correct_option`, `correct_response` | the correct answer, if the task has one |
| `confidence`, `outcome_value` | as recorded |
| `choice_quality_flag` | e.g. `no_response`, `deadline_exceeded` |
| `is_invalid`, `invalid_reason` | trial unusable (technical failure, or excluded by the authors from all analyses) |
| `trace_completeness`, `timing` | override the defaults from `study.csv` |
| `note` | your note on a problem in the source data of this trial |
| `factor.<name>` | design variables, e.g. `factor.set_size`, `factor.frame` |
| `measure.<name>` | trial-level process measures from the source, e.g. `measure.n_acquisitions` |
| `choice_payload.<name>` | further recoded values of the response |
| `source.<name>` | other source variables, kept for traceability |

### `participants.csv` (optional)

One row per participant. Without it, every participant gets `is_excluded: false`.

| column | meaning |
|---|---|
| `participant` | the same ID as in `trials.csv` (required) |
| `age_years`, `gender`, `education`, `country`, `language` | demography; `gender` as `female`, `male`, `nonbinary`, `other` |
| `experiment_id`, `group_id`, `group_role` | for studies with several experiments or with groups |
| `counterbalancing` | the version the participant got, as coded |
| `is_excluded`, `exclusion_reason` | excluded by the original authors (documented, not inferred) |
| `note` | your note |
| `demography.<name>`, `other.<name>`, `source.<name>` | further variables: demography, questionnaires and scores, source codes |

### `options.csv` (optional)

One row per option of a display: what the participant could choose.

| column | meaning |
|---|---|
| `display` | display ID (required) |
| `option_id` | e.g. `a`, `b`, `left`, `car` (required); never `correct` or `chosen` |
| `label`, `role`, `description` | e.g. `Gamble A`, `gamble`, `4000 with p = .8, otherwise 0` |
| `position_known` | `false` if the screen position is not recorded |
| `value.<attribute>` | the option's value on an attribute, e.g. `value.outcome`, `value.probability` (probabilities as proportions) |

### `areas.csv` (optional)

One row per area of a display: information-board boxes, areas of interest,
buttons, stimuli. Events point to areas with `area_id`.

| column | meaning |
|---|---|
| `display`, `area_id` | required; a cell of one option is named `option.attribute`, e.g. `a.outcome` |
| `label` | the area's name in the source, if different |
| `role` | `cell`, `option`, `attribute_header`, `stimulus`, `item`, `choice_button`, `response_button`, `response_scale`, ... |
| `option_id`, `attribute_id` | what the area belongs to and shows |
| `text`, `value`, `description`, `image_ref`, `file_name`, `cover_text` | the content: exact text, number shown, plain description, ... |
| `visibility` | `always`, `on_acquisition`, `after_event`, `rule_based` |
| `row`, `column` | position in a grid (from 1, top left) |
| `x_px`, `y_px`, `width_px`, `height_px` (or `_norm`), `anchor`, `slot` | position on screen, only if documented |
| `decode_provenance` | `converter_inferred` if you inferred the position or content |
| `content.<name>` | further content fields |

A display used by two or more trials becomes a layout (`layouts` in the
JSON), and the trials refer to it. A display used by one trial is written
into that trial. Attributes named in `options.csv` or `areas.csv` are added
to the display automatically.

### `attributes.csv` (optional)

Describes the attributes once for the whole study.

| column | meaning |
|---|---|
| `attribute_id` | required, e.g. `outcome` |
| `label`, `role`, `scale`, `unit` | e.g. `Outcome`, `outcome`, `numeric`, `CHF` |
| `higher_is_better` | `true`, `false`, or `NA` |
| `observability` | `displayed`, `pre_rated`, `hidden_generative`, `instructed` |

### `events.csv` (optional)

One row per row of process data in the source (rule 7 of the standard: one
source row = one event). Events are kept in the order of the file, so sort
them by time within each trial before you write the table.

| column | meaning |
|---|---|
| `participant`, `trial` | which trial (required); `session` as well if trial IDs repeat across sessions |
| `event_type` | required: `aoi_visit`, `aoi_fixation`, `fixation`, `box_open`, `cursor_click`, `response`, `choice`, ... (see the list in the schema) |
| `source_method` | the method that produced the event, e.g. `eye_tracking` |
| `onset_ms`, `duration_ms`, `offset_ms` | times from time zero; `NA` for unknown |
| `area_id` | an area of the trial's display; `option_id` and `attribute_id` are taken from the area unless you give them |
| `aoi_label` | the area's name in the source, if different |
| `x_px`, `y_px`, `x_norm`, `y_norm`, `pupil` | position and pupil size |
| `value_raw`, `value_numeric` | for acquisitions: the value shown; for responses: the response |
| `text` | for utterances |
| `quality_flag`, `is_onset_imputed`, `is_order_imputed`, `decode_provenance`, `screen_id` | see the schema |
| `payload.<name>` | further recorded values, e.g. `payload.distance_to_target_px` |

**The choice event**: every trial with a response needs exactly one event
of type `choice`. If `events.csv` has none for a trial, the converter adds
it at the end of the trace, at `rt_ms`, with the chosen option and the
response.

## Checks

The converter stops with a message naming the file, line and column when

- a column or a `study.csv` field is unknown, or a required one is missing;
- a number or a boolean cannot be read;
- a display, area or option is referred to but not defined;
- an event belongs to no trial, or a trial has more than one choice event;
- a `trial_order` appears twice for a participant;
- the result does not validate against the schema (when a validator is installed).

After it has run, check the folder with `tools/check_study.py`, which also
applies the rules of the standard that the schema cannot express.
