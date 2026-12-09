# pachur2018_gambles

Trace-101 conversion of: Pachur, T., Schulte-Mecklenbeck, M., Murphy, R. O., & Hertwig, R. (2018). Prospect theory reflects selective allocation of attention. *Journal of Experimental Psychology: General, 147*(2), 147–169. https://doi.org/10.1037/xge0000406

## Record

- **Zenodo DOI**: 10.5281/zenodo.25016805
- **Community**: [Trace-101](https://zenodo.org/communities/trace-101)
- **Converted by**: Michael Schulte-Mecklenbeck, University of Bern, GitHub michaelschulte.
- **Data collected by**: Thorsten Pachur, Michael Schulte-Mecklenbeck, Ryan O. Murphy, and Ralph Hertwig.

## Study

- **Method**: information board (MouselabWEB 1.0 beta, mouse-over mode), with response times.
- **Task**: Participants chose between two gambles with two outcomes each (in euros, between −100 and +100); one chosen gamble was played out for a bonus. Every outcome and probability was hidden in a box that opened when the cursor moved over it. In Experiment 2, boxes closed automatically after 300 ms; in the loss-attention condition loss outcomes stayed open 900 ms, in the gain-attention condition gain outcomes.
- **Sample**: Experiment 1: 90 participants, 91 problems (25 loss, 35 gain, 31 mixed) in each of two sessions about three weeks apart (16,378 trials). Experiment 2: 120 participants (control 39, loss attention 40, gain attention 41), 51 mixed problems in one session (6,119 trials).

## Source and licences

- **Raw data from**: https://osf.io/5semf/ (folder `Data/`).
- **Obtained on**: 2026-11-30.
- **Agreement of the authors**: needed, because the OSF project states no licence. Michael Schulte-Mecklenbeck is a co-author; the written agreement of the authors (`permission.txt`) is still to be obtained before the record is published.

The OSF event files contain IP addresses (Experiment 2), submission timestamps (both experiments) and lab subject codes. The files in `original_data/` are the cleaned versions prepared to replace the public OSF files: `ip` and `submitted` (Experiment 2) and the unnamed timestamp column (Experiment 1) are removed, and the subject codes (for example A0601R, which may be built from personal details) are replaced by the pseudonyms E1_001, E1_002, … and E2_001, … in order of first appearance. Row order and all other columns are unchanged. The conversion uses none of the removed columns.

| Files | Licence |
|---|---|
| `original_data.zip` | none stated at the source; shared with the agreement of the authors |
| `processed_data.zip` | CC BY-NC-SA 4.0 |
| `preprocess_data`, `test_reproduction` | MIT |

## Raw files

What each file in `original_data/` contains.

| File | Content |
|---|---|
| `Experiment 1.csv` | MouselabWEB log of Experiment 1, one row per recorded box opening (`mouseout`) or click on a choice button (`onclick`), with onset `boxin` and duration `boxtime` |
| `Experiment 2.csv` | the same for Experiment 2, plus condition `cond` and the position of the problem `task_position` |
| `Experiment 1_Demographics&Numeracy.csv` | age, sex and Berlin Numeracy Test score per participant of Experiment 1, by `SubjectNo` of session 1 |
| `Experiment 2_gamble problem IDs.csv` | outcomes and probabilities of the 51 problems of Experiment 2 |
| `README.txt` | the authors' description of the variables |

## Conversion

How the raw data map to the Trace-101 format.

| Trace-101 field | Raw variable | Notes |
|---|---|---|
| `participant.participant_id` | `subject` | P001–P090 Experiment 1, P091–P210 Experiment 2, in order of first appearance; the pseudonym is kept in `source_participant_id` |
| `participant.experiment_id` | file | `exp1`, `exp2` |
| `session.session_id` | `trial` | Experiment 1: S1, S2 (the column `trial` codes the session); Experiment 2: S1 |
| `session.condition`, `trial.factors.cond` | `cond` | Experiment 2: `base` (control), `loss` (loss attention), `gain` (gain attention) |
| `trial` | `subject` × `trial` × `task` | one trial per participant, session and problem |
| `trial.source_trial_id` | `id` | database id of the MouselabWEB page |
| `trial.trial_order` | `id`, `task_position` | see Time below |
| `trial.display.stimulus_id` | `task` | number of the problem |
| `trial.display.layout_variant` | `version`, `roword`, `colord` | for example `hor 0_1 0_2_1_3_4_5`: horizontal or vertical setup, order of rows and columns |
| `area_id` | `boxname` | `a1` → `a.outcome_1`, `a2` → `a.probability_1`, `a3` → `a.outcome_2`, `a4` → `a.probability_2`, same for `b`; `bA` → `button_a`, `bB` → `button_b` |
| `content.value_numeric`, `option.values` | `task` | from Table A1 of the article (Experiment 1, written into the script) and from the OSF file of problem IDs (Experiment 2) |
| `event` `aoi_visit` | `event` = `mouseout` | one row = one box opening (or hover over a button): onset `boxin`, duration `boxtime` |
| `event` `choice`, `response` | `event` = `onclick` | the last click of a trial is the choice, earlier clicks are responses; onset `boxin`, duration `boxtime` |
| `event.payload.counter` | `counter` | number of the opening in the trial; it skips openings that were not recorded |
| `choice.response`, `choice.option_id` | `choice` | `SpielA` → `a`, `SpielB` → `b` |
| `choice.rt_ms` | `boxin` of the last `onclick` | null in the 25 trials without a recorded click |
| `participant.demography`, `participant.other.berlin_numeracy_test` | demographics file | Experiment 1 only, matched by `SubjectNo` of session 1 (OSF README) |
| `participant.counterbalancing.assignment` | `order` | Experiment 1: version a or b; its meaning is not documented |
| `participant.source.SubjectNo` | `SubjectNo` | session-1 index of Experiment 1 |
| `trial.source` | `gambletype`, `period` | `period` (Experiment 1): set of problems (early, middle, late) |
| `study_info.acquisition_rules` | `cond` | auto-closing boxes of Experiment 2: `auto_close_300`, `auto_close_900` per area and trial |

- **Time**: milliseconds from the start of the trial page (`boxin`); the reference point is not documented and is assumed (`time_zero_basis` assumed). Trial order: Experiment 2 uses `task_position` (presentation order). Experiment 1 has no position column; within a session the trials follow the MouselabWEB database `id`, which increases with every submitted page (`trial_order_basis` source_index). Trials are numbered through both sessions (session 2 starts at T092).
- **Coordinates**: None; the source records no positions.
- **Areas**: Eight boxes (2 gambles × 2 outcomes × outcome and probability) and two choice buttons, defined by MouselabWEB. The mapping of `a1`–`b4` is confirmed by the source columns `type` and `cell`.
- **Exclusions**: None documented; no participant or trial is flagged.
- **Joining files**: The demographics of Experiment 1 are joined by `SubjectNo` of session 1. The problem values are joined by `task`.
- **Names**: `bA`, `bB` → `button_a`, `button_b`; `a1`–`b4` → `a.outcome_1` … `b.probability_2` (see the table). Attributes: `outcome_1`, `probability_1`, `outcome_2`, `probability_2` (x and y of the article).
- **Left out**: `expname` (recodes `order` and session in Experiment 1, `cond` in Experiment 2); `type`, `celltype`, `option`, `cell`, `celltypeF` (recode `boxname` and the sign of its outcome); `lag_option`, `lag_cell` (option and cell of the previous row). Not converted because they carry no information: `OT`, `DT`, `MT`, `RO` (0 in every row), `prev` (NA in every row).
- **Inferred by the converter**: The time zero (see Time). That the database `id` gives the order of trials in Experiment 1.

## Not converted or unknown

- Openings that were too brief were not recorded by the authors (OSF README, column `counter`): the shortest opening is 101 ms in Experiment 1 and 252 ms in Experiment 2. All trials therefore have `trace_completeness` partial.
- Experiment 2 has 274 box openings logged with `event` = `submit` and 12 with `mouseover` (instead of `mouseout`), with onset and duration like the others. They are converted as openings and flagged (`quality_flag` `logged_as_submit`, `logged_as_mouseover`).
- 25 trials (19 in Experiment 1, 6 in Experiment 2) have no recorded click: the choice comes from the column `choice`, its event has onset null, and `rt_ms` is null (`quality_flag` missing_timestamp).
- Experiment 1: 91 people took part; one did not attend session 2 and is not in the data. Experiment 2: one participant has 50 of the 51 problems (position 51 is missing).
- Box values are not in the event files (see Conversion). They agree with the outcome sign in `celltypeF` for every opened box, except zero outcomes, which `celltypeF` codes as negative in some loss problems. The IDs of the OSF problem file differ from Table A3 of the article, as the OSF README warns.
- Two database `id`s are shared by two trials each (different participants); trials are identified by participant, session and problem, so this has no effect.
- The supplement of the article (`Supplementary materials.docx` on OSF) is not included.

## Reproduction

`test_reproduction` compares the raw data, the converted data, and the article.

| Result | Location in article | Published | Raw data | Converted data |
|---|---|---|---|---|
| Number of participants (Exp. 1, Exp. 2) | pp. 150, 156 | 90, 120 | 90, 120 | 90, 120 |
| Number of trials (Exp. 1, Exp. 2) | | | 16,378, 6,119 | 16,378, 6,119 |
| Rows of process data (Exp. 1, Exp. 2) | | | 451,266, 134,596 | 451,266, 134,596 |
| Choices of A (Exp. 1, Exp. 2) | | | 8,256, 3,587 | 8,256, 3,587 |
| Total opening time per box | | | equal for all 10 boxes in both experiments | equal |
| Participants per condition (control, loss, gain) | p. 156 | 39, 40, 41 | 39, 40, 41 | 39, 40, 41 |
| Acquisitions per problem, Exp. 1 (session 1, session 2) | p. 153 | 26.4 (27.9, 24.8) | | 26.4 (27.9, 24.8) |
| Time per acquisition in ms, Exp. 1 (session 1, session 2) | p. 153 | 485.4 (505.3, 466.4) | | 485.9 (505.3, 466.4) |
| attentionLA, Exp. 2 (loss, control, gain) | p. 157 | 2.82, 1.00, 0.34 | | 2.82, 1.00, 0.34 |

**Deviations from the article**: Time per acquisition: the session values agree; the overall mean differs by 0.5 ms, probably because the article averaged differently across sessions. The definitions follow the article: acquisitions shorter than 100 ms removed; per participant the mean number of acquisitions and the median (across problems) of the median time per acquisition. For attentionLA, zero outcomes are left out; counting them as gains (as in the CPT analysis) gives 1.75, 0.63 and 0.28.

## How to run

Unpack `original_data.zip` and `processed_data.zip` next to the scripts. Then:

```bash
python3 preprocess_data.py
python3 test_reproduction.py
```

- **Software**: Python 3.8 or later, standard library only.
- **Run time**: about 10 seconds for each script.
