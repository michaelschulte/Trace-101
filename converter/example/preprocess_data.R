# Worked example: convert the fictional study in original_data/ to Trace-101.
#
# Step 1 reads the raw files and writes the converter's tables into tables/.
# Step 2 runs the converter, which writes processed_data/study.json.
#
# Copy csv_to_study.R next to this script (in the example it is found in the
# folder above). Run from the folder of this script:  Rscript preprocess_data.R

here <- tryCatch(dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE)[1]))),
                 error = function(e) getwd())
if (is.na(here)) here <- getwd()
converter <- c(file.path(here, "csv_to_study.R"), file.path(here, "..", "csv_to_study.R"))
source(converter[file.exists(converter)][1])

raw <- file.path(here, "original_data")
tables <- file.path(here, "tables")
dir.create(tables, showWarnings = FALSE)

read <- function(name) read.csv(file.path(raw, name), colClasses = "character", check.names = FALSE)
write <- function(name, df) write.csv(df, file.path(tables, name), row.names = FALSE, na = "", fileEncoding = "UTF-8")

choices <- read("choices.csv")
acquisitions <- read("acquisitions.csv")
problems <- read("problems.csv")

# ---- study.csv: one line per field of study_info
study <- matrix(c(
  "study_id", "example2026_gambles",
  "title", "A fictional Mouselab study (example for the Trace-101 converter)",
  "citation", "Example, A. (2026). A fictional Mouselab study. Not a real study.",
  "description", paste("Participants chose between two gambles whose outcomes and probabilities",
                       "were hidden in boxes that opened on mouse-over."),
  "task_domain", "risky_choice",
  "task_structure", "grid",
  "methods", "information_board; response_time",
  "source_tool", "MouselabWEB",
  "license", "CC-BY-NC-SA-4.0",
  "source_license", "NA",
  "data_url", "NA",
  "sharing_status", "private_archived",
  "ethics_statement", "NA",
  "timing", "timestamped",
  "time_zero", "onset of the board",
  "time_zero_basis", "documented",
  "acquisition.granularity", "visit",
  "acquisition.information_board.aoi_definition", "four boxes defined by MouselabWEB",
  "trace_completeness", "full",
  "rt_definition", "click on a choice button",
  "task", "choose the gamble you prefer"), ncol = 2, byrow = TRUE)
write("study.csv", data.frame(field = study[, 1], value = study[, 2]))

# ---- options.csv and areas.csv: one display per gamble problem
options <- list(); areas <- list()
for (i in seq_len(nrow(problems))) {
  p <- problems[i, ]
  d <- paste0("problem_", p$problem)
  for (g in c("a", "b")) {
    outcome <- p[[paste0(g, "_outcome")]]; prob <- p[[paste0(g, "_probability")]]
    options[[length(options) + 1]] <- data.frame(
      display = d, option_id = g, label = paste("Gamble", toupper(g)), role = "gamble",
      description = sprintf("%s with p = %s, otherwise 0", outcome, prob),
      value.outcome = outcome, value.probability = prob, check.names = FALSE)
    # row 1 = outcomes, row 2 = probabilities; column 1 = gamble A, 2 = gamble B
    col <- if (g == "a") 1 else 2
    areas[[length(areas) + 1]] <- data.frame(
      display = d, area_id = paste0(g, c(".outcome", ".probability")),
      label = paste0(toupper(g), c("o", "p")), role = "cell", option_id = g,
      attribute_id = c("outcome", "probability"), value = c(outcome, prob), row = 1:2, column = col)
  }
}
write("options.csv", do.call(rbind, options))
write("areas.csv", do.call(rbind, areas))
write("attributes.csv", data.frame(
  attribute_id = c("outcome", "probability"), role = c("outcome", "probability"),
  unit = c("points", "probability"), higher_is_better = c("true", "NA"),
  observability = "displayed"))

# ---- participants.csv
first <- choices[!duplicated(choices$subj), ]
write("participants.csv", data.frame(
  participant = first$subj, age_years = first$age,
  gender = c(f = "female", m = "male")[first$sex],
  is_excluded = ifelse(first$excluded == "1", "true", "false"),
  exclusion_reason = ifelse(first$excluded == "1", "failed the attention check", "")))

# ---- trials.csv
write("trials.csv", data.frame(
  participant = choices$subj, trial = choices$trial, trial_order = choices$trial,
  display = paste0("problem_", choices$problem), stimulus_id = choices$problem,
  choice_option = tolower(choices$choice), response = choices$choice, rt_ms = choices$rt))

# ---- events.csv: one opening of a box = one aoi_visit
box <- c(Ao = "a.outcome", Ap = "a.probability", Bo = "b.outcome", Bp = "b.probability")
write("events.csv", data.frame(
  participant = acquisitions$subj, trial = acquisitions$trial, event_type = "aoi_visit",
  source_method = "information_board", onset_ms = acquisitions$onset,
  duration_ms = acquisitions$duration, area_id = unname(box[acquisitions$box]),
  aoi_label = acquisitions$box))

# ---- step 2: the converter writes processed_data/study.json
csv_to_study(tables, file.path(here, "processed_data", "study.json"))
