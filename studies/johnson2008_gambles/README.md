# johnson2008_gambles

Trace-101 conversion of: Johnson, E. J., Schulte-Mecklenbeck, M., & Willemsen, M. C. (2008). Process models deserve process data: Comment on Brandstätter, Gigerenzer, and Hertwig (2006). *Psychological Review, 115*(1), 263–272. https://doi.org/10.1037/0033-295X.115.1.263

## Record

- **Zenodo DOI**: 10.5281/zenodo.25016799
- **Community**: [Trace-101](https://zenodo.org/communities/trace-101)
- **Converted by**: Michael Schulte-Mecklenbeck, University of Bern, michaelschulte.
- **Data collected by**: Eric J. Johnson, Michael Schulte-Mecklenbeck, Martijn C. Willemsen.

## Study

- **Method**: information board (MouselabWEB, online), with response times.
- **Task**: Participants chose between two gambles, A and B, each with two outcomes and their probabilities. The gamble pairs are pairs 1, 3, 7, 9, 12, 15, 17 and 19 of Brandstätter et al. (2006). The eight values were hidden in boxes that opened while the cursor was on them; a click on "I choose Gamble A" or "I choose Gamble B" ended the choice.
- **Sample**: 47 participants with 358 choices between two-outcome gambles (8 per participant; 7 participants have 1 to 7). The article reports 77 participants and also choices between five-outcome gambles, which are not in the source file.

## Source and licences

- **Raw data from**: own data (MouselabWEB database export of the authors; not published before).
- **Obtained on**: 2026-11-27 (copy in the authors' archive).
- **Agreement of the authors**: own data. Michael Schulte-Mecklenbeck is an author of the original study.

| Files | Licence |
|---|---|
| `original_data.zip` | CC BY-NC-SA 4.0 (own data, first published here) |
| `processed_data.zip` | CC BY-NC-SA 4.0 |
| `preprocess_data`, `test_reproduction` | MIT |

## Raw files

What each file in `original_data/` contains.

| File | Content |
|---|---|
| `2options_base.csv` | MouselabWEB event log, one row per event: `id` (page record = trial), `expname` (PH4748: horizontal setup, PH7478: vertical setup), `subject` (MouselabWEB subject number), `condnum` (MouselabWEB condition number), `choice` (the option chosen on the page), `event`, `name`, `value`, `time` (ms), `WPorder` (page code). The columns `ip` and `submitted` (IP address and time of submission) of the database export were removed before sharing. |

Events: `onload` (page loaded), `subject` and `order` (configuration logged at load: condition number, order of rows and columns), `mouseover` and `mouseout` on a box or a choice button (the value shown is logged on `mouseover`), `onclick` on a choice button, `submit` (two rows per submission: `submit` and `succeeded` or `failed`). Box names: `W` outcome, `P` probability, `a`/`b` gamble, `1`/`2` branch (`Wa1` is the first outcome of gamble A). `WPorder` codes the page: `2` (two outcomes), setup `H` or `V`, Latin-square variant `1` to `4`, and the number of the gamble pair (`2H307`: horizontal, variant 3, pair 7).

## Conversion

How the raw data map to the Trace-101 format.

| Trace-101 field | Raw variable | Notes |
|---|---|---|
| `participant_id` | `expname`, `subject` | P001 to P047 in order of first appearance in the file |
| `trial_order` | `id` | order of the ids within a participant; it equals the order of the submission times |
| `source_trial_id` | `id` | |
| `display.layout_variant` | `WPorder` | setup and Latin-square variant, for example `H3` |
| `display.stimulus_id` | `WPorder` | number of the gamble pair; by content for 8 trials (see below) |
| `participant.counterbalancing` | `expname` | setup of the board, between subjects |
| `trace` `aoi_visit` | `mouseover` + `mouseout` | one visit per pair of rows of the same box; onset = `mouseover` time, offset = `mouseout` time |
| `trace` `box_open`, `box_close`, `cursor_enter_aoi`, `cursor_exit_aoi` | `mouseover` or `mouseout` without its partner | on boxes and on choice buttons |
| `trace` `stimulus_onset` | `onload` | |
| `trace` `choice`, `response` | `onclick` | the last click is the choice, earlier clicks are responses |
| `trace` `trial_end` | `submit` | one event per row; the value (`submit`, `succeeded`, `failed`) in `payload.submit` |
| `choice.response` | `choice` | `GambleA`/`GambleB` in PH4748, `ChoiceA`/`ChoiceB` in PH7478 |
| `choice.option_id` | `choice` | last letter: `a` or `b` |
| `choice.rt_ms` | `time` of the last `onclick` | |
| `trial.source` | `WPorder`, `order` rows | `order_row`, `order_col` |

- **Time**: ms from the start of the MouselabWEB timer when the page was loaded (assumed; the `onload` event is logged 300 to 900 ms later).
- **Coordinates**: none. The positions of the boxes were counterbalanced (Latin square) and are not documented per page.
- **Areas**: eight boxes, `a.outcome_1` (`Wa1`) to `b.probability_2` (`Pb2`), and the two choice buttons `gamblea`, `gambleb`, defined by MouselabWEB.
- **Exclusions**: none documented. The article removed acquisitions shorter than 100 ms for its analyses; all acquisitions are kept.
- **Joining files**: one file.
- **Names**: `Wa1` → `a.outcome_1` (and so on for all boxes), `GambleA` → `gamblea`, `GambleB` → `gambleb`, gamble A and B → options `a`, `b`.
- **Left out**: `subject` (the participant is identified by `participant_id`), `condnum` and the `subject` event (its value repeats `condnum`), which the authors' analyses do not use.
- **Inferred by the converter**: time zero (see Time). The values shown on a page are taken from the boxes of the same gamble pair in the horizontal setup, where every box name logs one value per pair. On pages of the vertical setup (PH7478, variants 1 and 4), 167 box openings are logged under the name of another box: a box shows the value of the second branch of the other gamble, and within a trial one name logs two values. These openings are assigned to the box whose value they show (`decode_provenance` `converter_inferred`, `quality_flag` `source_conflict`, the source name in `aoi_label`). 8 trials with page code `2V407` show the values of pair 9, not 7 (the code `2V409` does not occur); their `stimulus_id` is 9 and they have a note.

## Not converted or unknown

- Choices between five-outcome gambles and the 30 further participants of the article: not in the source file.
- In gamble pairs 1, 9 and 12, the probabilities logged for the first branches (`Pa1`, `Pb1`) do not sum to 1 with those of the second branches within a gamble (pair 1: A 2000 with .4, 500 with .4; B 2000 with .6, 1000 with .6). They appear to be swapped between the gambles in the experiment pages; whether participants saw them swapped cannot be decided from the data. The values are kept as logged.
- 29 rows of hovers over a choice button and 2 rows of box openings (one `mouseover`, one `mouseout`) lack their partner row; they are single events without duration.

## Reproduction

`test_reproduction` compares the raw data, the converted data, and the article.

| Result | Location in article | Published | Raw data | Converted data |
|---|---|---|---|---|
| Number of participants | Appendix A | 77 | 47 | 47 |
| Number of trials (two-outcome gambles) | | | 358 | 358 |
| Rows of process data (mouseover, mouseout, onclick, onload, submit) | | | 20,100 | 20,100 |
| Choices of gamble A / B | | | 167 / 191 | 167 / 191 |
| Total dwell time on all boxes and buttons (ms), alternating rows | | | 5,073,518 | 5,073,518 |
| Acquisitions of the 8 boxes per choice, ≥ 100 ms | p. 266 | 26.7 | | 18.7 |
| Mean decision time (s) | p. 266 | 21.0 | | 19.3 |

**Deviations from the article**: The source file contains 47 of the 77 participants of the article, and the article does not say which participants entered its analyses of the two-outcome gambles. The number of acquisitions and the decision time therefore differ; the article's values are averages over its sample.

## How to run

Unpack `original_data.zip` and `processed_data.zip` next to the scripts. Then:

```bash
python3 preprocess_data.py
python3 test_reproduction.py
```

- **Software**: Python 3.8 or later, standard library only.
- **Run time**: about 5 seconds.
