# schultemecklenbeck2017_gambles

Trace-101 conversion of: Schulte-Mecklenbeck, M., Kühberger, A., Gagl, B., & Hutzler, F. (2017). Inducing thought processes: Bringing process measures and cognitive processes closer together. *Journal of Behavioral Decision Making, 30*(5), 1001–1013. https://doi.org/10.1002/bdm.2007

## Record

- **Zenodo DOI**: TODO: reserve on Zenodo
- **Community**: [Trace-101](https://zenodo.org/communities/trace-101)
- **Converted by**: Michael Schulte-Mecklenbeck, University of Bern, michaelschulte.
- **Data collected by**: Michael Schulte-Mecklenbeck, Anton Kühberger, Benjamin Gagl, Florian Hutzler.

## Study

- **Method**: eye-tracking (EyeLink CL, 1000 Hz, right eye).
- **Task**: Participants chose between two gambles, A and B, each with two outcomes and their probabilities, shown as eight numbers in a 2 × 4 matrix (horizontal or vertical format, between subjects); they answered on a game pad. Each participant saw the 24 gamble problems of Appendix A twice: once without instruction (FREE, called NO in the article) and once instructed to maximise expected value (EV) or to follow the priority heuristic (PH), between subjects.
- **Sample**: 48 participants (24 EV, 24 PH), 48 trials each, 2,304 trials, 133,005 fixations on the eight areas.

## Source and licences

- **Raw data from**: https://github.com/michaelschulte/InducingCognitiveProcesses (`data/0_rawdata.csv`, `README.md`, `0_ImportData.R`, `1_DataCleaning.R`).
- **Obtained on**: 2026-06-13 (copy in the authors' archive; identical to the repository).
- **Agreement of the authors**: own data. Michael Schulte-Mecklenbeck is the first author of the original study.

| Files | Licence |
|---|---|
| `original_data.zip` | none stated at the source (own data; the repository has no licence) |
| `processed_data.zip` | CC BY-NC-SA 4.0 |
| `preprocess_data`, `test_reproduction` | MIT |

## Raw files

What each file in `original_data/` contains.

| File | Content |
|---|---|
| `0_rawdata.csv` | One row per fixation on one of the eight areas (lines end in CR): `vp` (participant number), `list` (counterbalancing list l1–l8), `orientation` (h horizontal, q vertical), `gamble` (problem g1–g24), `stimcode` (the eight label_value pairs of the display, in screen position order), `condition` (FREE, EV, PH), `AOI` (area label), `fixtime` (fixation duration in ms), `nfixAOI` (number of the fixation within the run on the area), `nfixGesamt` (number of the fixation in the trial), `position` (screen position pos1–pos8), `PHrelations` (relation of the area to the steps of the priority heuristic), `RealValue` (value in the fixated area), `choice` (A or B, on the last row of a trial; NA otherwise). |
| `README.md` | Description of the study and the variables (of the cleaned file). |
| `0_ImportData.R`, `1_DataCleaning.R` | The authors' scripts: import, recoding of gamble numbers to the problems of Appendix A, gamble type and number of reasons, the reassignment of participant 23, the order of the blocks. |

The files `1_raw.RDS` and `2_raw_clean.RDS` of the repository are outputs of the two scripts and are not included.

## Conversion

How the raw data map to the Trace-101 format.

| Trace-101 field | Raw variable | Notes |
|---|---|---|
| `participant_id` | `vp` | P001 to P048 in order of first appearance; `vp` in `source_participant_id` |
| `trial_order` | row order | file order within a participant (see Not converted or unknown) |
| `block_id`, `condition`, `factors.condition` | `condition` | FREE, EV, PH |
| `factors.group` | `condition` | the instructed strategy of the participant (EV or PH), in all 48 trials |
| `factors.gambletype`, `factors.reasons` | `gamble` | loss or gain; one, two or three reasons; as classified in `1_DataCleaning.R` |
| `display.stimulus_id` | `gamble` | g1–g24; the problem number of Appendix A is in `trial.source.task` |
| `display.layout_variant` | `orientation` | h or q |
| `display.areas`, `display.options` | `stimcode` | area, position slot and value of each of the eight cells |
| `participant.counterbalancing` | `orientation`, `list` | for example `q_l1` |
| `trace` `aoi_fixation` | one row | `duration_ms` = `fixtime`, area from `position` and `stimcode`, `aoi_label` = `AOI`; `nfixAOI`, `PHrelations`, `RealValue` in `payload` |
| `trace` `choice`, `choice.response` | `choice` | `choice.option_id` a or b |
| `trial.source` | `gamble`, `stimcode`, `list`, `orientation` | and `task`, the problem number of Appendix A |

- **Time**: no time stamps. The source records the duration and the order of the fixations, not their onsets; `onset_ms` is null, `timing` is `duration_only`. Time zero is the onset of the gamble problem screen (assumed). Response times were not recorded.
- **Coordinates**: none. The positions of the areas are given as the slots `pos1`–`pos8` of the source; their layout on screen is shown only schematically in Figure 1 of the article.
- **Areas**: eight 60 × 60 px areas around the numbers, defined by the authors. Area `a.outcome_1` is the outcome of the first branch of gamble A, and so on. Pair k of `stimcode` is the cell at screen position k; positions 1–4 hold gamble A, 5–8 gamble B, and positions (1, 2), (3, 4), (5, 6), (7, 8) are the outcome–probability pairs. The outcome or probability is read from the label (`g` outcome, `c` probability), the gamble and the branch from the position.
- **Exclusions**: two participants who could not be calibrated are not in the data. No trials are excluded. Fixations shorter than 50 ms were removed by the authors before the data were shared.
- **Joining files**: one file.
- **Names**: the area labels of the source (`g1s1`, `c2s2`, ...) do not identify the gamble and branch reliably (some codes repeat a label), so the areas are named `a.outcome_1` to `b.probability_2`; the source label is in `aoi_label` and in the area `label`. Gamble A and B → options `a`, `b`. The instructed strategy of the participant → `factors.group`. Payload keys are the source names in lower case (`nfixaoi`, `phrelations`, `realvalue`).
- **Left out**: `nfixGesamt` (equal to `event_index`).
- **Inferred by the converter**: time zero; the gamble and branch of each area from its position (verified: every `AOI` label equals the label at its position in `stimcode`; gamble A at positions 1–4 matches Gamble A of Table A1 for every problem that could be checked). Participant 23 is filed under `vp` 25 with the horizontal format and is reassigned, as in `1_DataCleaning.R` (note on the participant).

## Not converted or unknown

- **Order of the blocks.** The article says that all participants did the uninstructed block first; in the file, 15 participants have the instructed block first. The authors' script takes the order of the blocks from the file ("which order did participants encounter"), so `trial_order` follows the file. Within a block the problems were randomised; the file order is taken as the order of presentation.
- **RealValue.** In one version of problem g10 (`stimcode` beginning `c1s1_0.45_g1s1_6000`), `RealValue` differs from the value at the fixated position in 152 fixations; it seems to come from another version of the problem. The area and value of these fixations follow the position and `stimcode`; `RealValue` is kept unchanged in the payload and the events have `quality_flag` `source_conflict`.
- **Displayed values that differ between versions.** In 8 of the 24 problems (Appendix A problems 5, 9, 10, 11, 12, 15, 20, 23; source g7, g8, g2, g3, g15, g16, g17, g18), one of the four counterbalancing versions shows one value that differs from the other three versions, for example −400 instead of −500 in problem 5 and −1,000 instead of −100 in problem 9 (Table A1 lists −500 and −100). The authors' script `1_DataCleaning.R` also lists these values. The data keep what the stimulus code shows.
- Saccades, blinks and fixations outside the eight areas are not in the source (`trace_completeness` `partial`). The unit of the outcomes is not reported.

## Reproduction

`test_reproduction` compares the raw data, the converted data, and the article.

| Result | Location in article | Published | Raw data | Converted data |
|---|---|---|---|---|
| Number of participants | Method, Participants | 48 | 48 | 48 |
| Number of trials | | | 2,304 | 2,304 |
| Fixations | | | 133,005 | 133,005 |
| Choices of gamble A / B | | | 1,103 / 1,201 | 1,103 / 1,201 |
| Total fixation time on gamble A / B (ms) | | | 21,447,355 / 16,703,159 | 21,447,355 / 16,703,159 |
| Fixations per problem, EV (SD) | Results, Fixation frequencies | 91.6 (24.3) | | 91.6 (42.7) |
| Fixations per problem, PH (SD) | Results, Fixation frequencies | 69.3 (9.2) | | 69.4 (20.0) |
| Fixations per problem, no instruction (SD) | Results, Fixation frequencies | 34.9 (6.4) | | 34.9 (13.9) |
| Choices of the higher-EV gamble, EV, problems 3, 6, 9, 11, 14, 17, 20, 23 | Results, Choices | 62% | | 66% |
| Choices of the higher-EV gamble, no instruction, same problems | Results, Choices | 58% | | 60% |

Total fixation time per area label and per screen position also agree between raw and converted data.

**Deviations from the article**: The mean numbers of fixations agree. The standard deviations do not: the converted data give the SD across participants' means; the article does not say over which unit its SD was computed (the SD across problems does not match either). The proportions of higher-EV choices are 4 and 2 percentage points higher than reported; the article does not say how it treated the versions of a problem whose displayed values differ from Table A1, which can change the higher-EV gamble.

## How to run

Unpack `original_data.zip` and `processed_data.zip` next to the scripts. Then:

```bash
python3 preprocess_data.py
python3 test_reproduction.py
```

- **Software**: Python 3.8 or later, standard library only.
- **Run time**: about 3 seconds.
