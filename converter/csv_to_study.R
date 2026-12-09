# Convert a folder of simple CSV tables into a Trace-101 study.json.
#
# Usage:
#   Rscript csv_to_study.R TABLES_FOLDER OUTPUT_JSON
#
# or from your own R script:
#   source("csv_to_study.R")
#   csv_to_study("tables", "processed_data/study.json")
#
# The tables (UTF-8 CSV with a header row; see converter/README.md):
#   study.csv         required  two columns, field and value: the study information
#   trials.csv        required  one row per trial: who, which display, the response
#   participants.csv  optional  one row per participant: demography, exclusions
#   options.csv       optional  one row per option of a display
#   areas.csv         optional  one row per area of a display (boxes, AOIs, buttons)
#   attributes.csv    optional  one row per attribute (outcome, probability, ...)
#   events.csv        optional  one row per process event (visits, fixations, clicks)
#
# Cells: an empty cell leaves a field out; NA writes null (unknown). Columns with a
# prefix (factor., source., payload., value., other., measure., choice_payload.,
# acquisition.) go into the matching object of the standard; numbers and
# true/false in these columns are typed automatically. A column the converter does
# not know stops the conversion, so that nothing is lost silently.
#
# Requires the package jsonlite (install.packages("jsonlite")). If the package
# jsonvalidate is installed, the result is checked against the schema.
# The Python version, csv_to_study.py, writes the same file.

SCHEMA_VERSION <- "0.4.1"
NULL_TOKENS <- c("NA", "null")
TRUE_TOKENS <- c("true", "TRUE", "True", "1", "yes")
FALSE_TOKENS <- c("false", "FALSE", "False", "0", "no")
INT_RE <- "^-?[0-9]+$"
NUM_RE <- "^-?([0-9]+\\.?[0-9]*|\\.[0-9]+)([eE][-+]?[0-9]+)?$"
JSON_NULL <- NA  # written as null

stop_conv <- function(...) stop(paste0(...), call. = FALSE)
empty_object <- function() setNames(list(), character(0))

# ------------------------------------------------------------------ cells
auto_value <- function(v) {
  if (v == "" || v %in% NULL_TOKENS) return(JSON_NULL)
  if (grepl(INT_RE, v) || grepl(NUM_RE, v)) return(as.numeric(v))
  if (v %in% c("true", "TRUE", "True")) return(TRUE)
  if (v %in% c("false", "FALSE", "False")) return(FALSE)
  v
}
num_value <- function(v, where) {
  if (v %in% NULL_TOKENS) return(JSON_NULL)
  if (grepl(INT_RE, v) || grepl(NUM_RE, v)) return(as.numeric(v))
  stop_conv(where, ": '", v, "' is not a number")
}
int_value <- function(v, where) {
  x <- num_value(v, where)
  if (!is.na(x) && x != round(x)) stop_conv(where, ": '", v, "' is not a whole number")
  x
}
bool_value <- function(v, where) {
  if (v %in% NULL_TOKENS) return(JSON_NULL)
  if (v %in% TRUE_TOKENS) return(TRUE)
  if (v %in% FALSE_TOKENS) return(FALSE)
  stop_conv(where, ": '", v, "' is not true or false")
}
text_value <- function(v, where) if (v %in% NULL_TOKENS) JSON_NULL else v
num_or_text <- function(v, where) auto_value(v)

cell <- function(row, col) if (col %in% names(row)) row[[col]] else ""

# obj[[key]] <- typed row[[col]] if the cell is not empty
put <- function(obj, key, row, col, kind, where) {
  v <- cell(row, col)
  if (v == "") return(obj)
  obj[[key]] <- kind(v, paste0(where, ", column ", col))
  obj
}

prefixed <- function(row, prefix) {
  out <- empty_object()
  for (k in names(row)) {
    if (startsWith(k, prefix) && nchar(k) > nchar(prefix)) out[[substring(k, nchar(prefix) + 1)]] <- auto_value(row[[k]])
  }
  out
}

# ------------------------------------------------------------------ tables
read_table <- function(folder, name, required = FALSE) {
  path <- file.path(folder, name)
  if (!file.exists(path)) {
    if (required) stop_conv(name, " is missing in ", folder)
    return(NULL)
  }
  df <- utils::read.csv(path, colClasses = "character", na.strings = character(0), check.names = FALSE,
                        fileEncoding = "UTF-8-BOM", strip.white = TRUE)
  names(df) <- trimws(names(df))
  rows <- lapply(seq_len(nrow(df)), function(i) {
    r <- as.list(df[i, , drop = FALSE])
    lapply(r, function(x) trimws(as.character(x)))
  })
  list(header = names(df), rows = rows)
}

check_columns <- function(name, header, known, prefixes) {
  is_known <- header %in% known | vapply(header, function(h) any(startsWith(h, prefixes)), logical(1))
  if (length(prefixes) == 0) is_known <- header %in% known
  if (!all(is_known)) {
    stop_conv(name, ": unknown column(s) ", paste(header[!is_known], collapse = ", "),
              ". Known columns: ", paste(sort(known), collapse = ", "),
              "; free columns start with ", paste(prefixes, collapse = ", "))
  }
}

# ------------------------------------------------------------------ study.csv
STUDY_TEXT <- c("study_id", "title", "citation", "doi_or_url", "description", "task_domain", "task_structure",
                "license", "sharing_status", "ethics_statement", "contact", "timing", "time_zero",
                "time_zero_basis", "source_tool", "data_url", "source_license", "missing_data", "note")
STUDY_LIST <- c("methods", "keywords")
STUDY_REQUIRED <- c("study_id", "citation", "task_domain", "task_structure", "methods", "license",
                    "source_license", "sharing_status", "ethics_statement", "time_zero")
STUDY_NULLABLE <- c("ethics_statement", "data_url", "source_license", "missing_data", "note")
STUDY_DEFAULTS <- c("trial_order_basis", "trace_completeness", "rt_definition", "task")

study_info <- function(folder) {
  t <- read_table(folder, "study.csv", required = TRUE)
  if (!identical(t$header[1:2], c("field", "value"))) stop_conv("study.csv: the header must be field,value")
  info <- empty_object(); defaults <- list(); acquisition <- empty_object()
  for (n in seq_along(t$rows)) {
    row <- t$rows[[n]]; field <- row$field; value <- row$value
    where <- paste0("study.csv line ", n + 1)
    if (field == "") next
    if (field %in% STUDY_TEXT) {
      if (value %in% NULL_TOKENS) {
        if (!field %in% STUDY_NULLABLE) stop_conv(where, ": ", field, " cannot be NA")
        info[field] <- list(JSON_NULL)
      } else if (value != "") info[[field]] <- value
    } else if (field %in% STUDY_LIST) {
      parts <- trimws(strsplit(value, ";", fixed = TRUE)[[1]])
      info[[field]] <- as.list(parts[parts != ""])
    } else if (field %in% STUDY_DEFAULTS) {
      if (value != "") defaults[[field]] <- value
    } else if (startsWith(field, "acquisition.")) {
      parts <- strsplit(field, ".", fixed = TRUE)[[1]][-1]
      if (length(parts) == 1) {
        acquisition[parts[1]] <- list(auto_value(value))
      } else if (length(parts) == 2) {
        if (is.null(acquisition[[parts[1]]])) acquisition[[parts[1]]] <- empty_object()
        acquisition[[parts[1]]][parts[2]] <- list(auto_value(value))
      } else stop_conv(where, ": ", field, " has too many parts (acquisition.method.key)")
    } else {
      stop_conv(where, ": unknown field ", field, ". Known: ",
                paste(c(STUDY_TEXT, STUDY_LIST, STUDY_DEFAULTS), collapse = ", "), ", acquisition.*")
    }
  }
  missing <- setdiff(STUDY_REQUIRED, names(info))
  if (length(missing)) stop_conv("study.csv: required field(s) missing: ", paste(missing, collapse = ", "),
                                 " (write NA where the value is unknown and the field allows it)")
  if (length(acquisition)) info[["acquisition"]] <- acquisition
  list(info = info, defaults = defaults)
}

# ------------------------------------------------------------------ displays
OPTION_COLS <- c("display", "option_id", "label", "role", "description", "position_known")
AREA_COLS <- c("display", "area_id", "label", "role", "option_id", "attribute_id", "text", "value",
               "description", "image_ref", "file_name", "cover_text", "visibility", "availability",
               "row", "column", "x_px", "y_px", "width_px", "height_px", "x_norm", "y_norm",
               "width_norm", "height_norm", "anchor", "slot", "decode_provenance")
ATTRIBUTE_COLS <- c("attribute_id", "label", "role", "scale", "unit", "higher_is_better", "observability")

read_displays <- function(folder) {
  disp <- list(); attributes <- list(); attr_order <- character(0)
  get_d <- function(d) if (is.null(disp[[d]])) list(options = list(), areas = list(), attribute_ids = character(0)) else disp[[d]]
  note_attribute <- function(d, a) {
    x <- get_d(d)
    if (!is.null(a) && !is.na(a) && a != "" && !a %in% x$attribute_ids) x$attribute_ids <- c(x$attribute_ids, a)
    disp[[d]] <<- x
  }

  t <- read_table(folder, "attributes.csv")
  if (!is.null(t)) {
    check_columns("attributes.csv", t$header, ATTRIBUTE_COLS, character(0))
    for (n in seq_along(t$rows)) {
      row <- t$rows[[n]]; w <- paste0("attributes.csv line ", n + 1)
      if (cell(row, "attribute_id") == "") stop_conv(w, ": attribute_id is empty")
      a <- list(attribute_id = row$attribute_id)
      for (col in c("label", "role", "scale", "unit", "observability")) a <- put(a, col, row, col, text_value, w)
      a <- put(a, "higher_is_better", row, "higher_is_better", bool_value, w)
      attributes[[row$attribute_id]] <- a
    }
  }

  t <- read_table(folder, "options.csv")
  if (!is.null(t)) {
    check_columns("options.csv", t$header, OPTION_COLS, "value.")
    for (n in seq_along(t$rows)) {
      row <- t$rows[[n]]; w <- paste0("options.csv line ", n + 1)
      if (cell(row, "display") == "" || cell(row, "option_id") == "") stop_conv(w, ": display and option_id are required")
      o <- list(option_id = row$option_id)
      for (col in c("label", "role", "description")) o <- put(o, col, row, col, text_value, w)
      o <- put(o, "position_known", row, "position_known", bool_value, w)
      values <- prefixed(row, "value.")
      if (length(values)) {
        o$values <- values
        for (a in names(values)) note_attribute(row$display, a)
      }
      x <- get_d(row$display)
      if (row$option_id %in% vapply(x$options, function(z) z$option_id, "")) {
        stop_conv(w, ": option ", row$option_id, " appears twice in display ", row$display)
      }
      x$options[[length(x$options) + 1]] <- o
      disp[[row$display]] <- x
    }
  }

  t <- read_table(folder, "areas.csv")
  if (!is.null(t)) {
    check_columns("areas.csv", t$header, AREA_COLS, "content.")
    for (n in seq_along(t$rows)) {
      row <- t$rows[[n]]; w <- paste0("areas.csv line ", n + 1)
      if (cell(row, "display") == "" || cell(row, "area_id") == "") stop_conv(w, ": display and area_id are required")
      a <- list(area_id = row$area_id)
      for (col in c("label", "role", "option_id", "attribute_id", "visibility", "availability", "decode_provenance")) {
        a <- put(a, col, row, col, text_value, w)
      }
      content <- empty_object()
      content <- put(content, "text", row, "text", text_value, w)
      content <- put(content, "value_numeric", row, "value", num_value, w)
      for (col in c("description", "image_ref", "file_name", "cover_text")) content <- put(content, col, row, col, text_value, w)
      extra <- prefixed(row, "content.")
      for (k in names(extra)) if (!(length(extra[[k]]) == 1 && is.na(extra[[k]]))) content[[k]] <- extra[[k]]
      if (length(content)) a$content <- content
      position <- empty_object()
      for (col in c("row", "column")) position <- put(position, col, row, col, int_value, w)
      for (col in c("x_px", "y_px", "width_px", "height_px", "x_norm", "y_norm", "width_norm", "height_norm")) {
        position <- put(position, col, row, col, num_value, w)
      }
      for (col in c("anchor", "slot")) position <- put(position, col, row, col, text_value, w)
      if (length(position)) a$position <- position
      x <- get_d(row$display)
      if (row$area_id %in% vapply(x$areas, function(z) z$area_id, "")) {
        stop_conv(w, ": area ", row$area_id, " appears twice in display ", row$display)
      }
      if (!is.null(a$option_id) && !is.na(a$option_id) &&
          !a$option_id %in% vapply(x$options, function(z) z$option_id, "")) {
        stop_conv(w, ": option ", a$option_id, " is not in options.csv for display ", row$display)
      }
      x$areas[[length(x$areas) + 1]] <- a
      disp[[row$display]] <- x
      note_attribute(row$display, a$attribute_id)
    }
  }
  for (d in names(disp)) for (a in disp[[d]]$attribute_ids) {
    if (is.null(attributes[[a]])) attributes[[a]] <- list(attribute_id = a)
  }
  list(displays = disp, attributes = attributes)
}

display_content <- function(d, attributes) {
  content <- empty_object()
  if (length(d$options)) content$options <- d$options
  if (length(d$attribute_ids)) content$attributes <- unname(lapply(d$attribute_ids, function(a) attributes[[a]]))
  if (length(d$areas)) content$areas <- d$areas
  content
}

# ------------------------------------------------------------------ participants
PARTICIPANT_COLS <- c("participant", "experiment_id", "group_id", "group_role", "age_years", "gender",
                      "education", "country", "language", "counterbalancing", "is_excluded",
                      "exclusion_reason", "note")

participant_table <- function(folder) {
  t <- read_table(folder, "participants.csv")
  if (is.null(t)) return(list())
  check_columns("participants.csv", t$header, PARTICIPANT_COLS, c("other.", "source.", "demography."))
  out <- list()
  for (n in seq_along(t$rows)) {
    row <- t$rows[[n]]; w <- paste0("participants.csv line ", n + 1)
    if (cell(row, "participant") == "") stop_conv(w, ": participant is empty")
    if (!is.null(out[[row$participant]])) stop_conv(w, ": participant ", row$participant, " appears twice")
    out[[row$participant]] <- list(row = row, where = w)
  }
  out
}

participant_object <- function(pid, source_id, entry) {
  p <- list(participant_id = pid)
  if (is.null(entry)) {
    p$source_participant_id <- source_id
    p$is_excluded <- FALSE
    return(p)
  }
  row <- entry$row; w <- entry$where
  for (col in c("experiment_id", "group_id", "group_role")) p <- put(p, col, row, col, text_value, w)
  demography <- empty_object()
  demography <- put(demography, "age_years", row, "age_years", num_value, w)
  for (col in c("gender", "education", "country", "language")) demography <- put(demography, col, row, col, text_value, w)
  extra <- prefixed(row, "demography.")
  for (k in names(extra)) demography[k] <- list(extra[[k]])
  if (length(demography)) p$demography <- demography
  other <- prefixed(row, "other.")
  if (length(other)) p$other <- other
  if (cell(row, "counterbalancing") != "") p$counterbalancing <- list(assignment = text_value(row$counterbalancing, w))
  p$is_excluded <- if (cell(row, "is_excluded") != "") bool_value(row$is_excluded, w) else FALSE
  if (is.na(p$is_excluded)) stop_conv(w, ": is_excluded must be true or false")
  p <- put(p, "exclusion_reason", row, "exclusion_reason", text_value, w)
  p$source_participant_id <- source_id
  p <- put(p, "note", row, "note", text_value, w)
  source <- prefixed(row, "source.")
  if (length(source)) p$source <- source
  p
}

# ------------------------------------------------------------------ events
EVENT_COLS <- c("participant", "session", "trial", "event_type", "onset_ms", "duration_ms", "offset_ms",
                "area_id", "option_id", "attribute_id", "aoi_label", "source_method", "screen_id",
                "value_raw", "value_numeric", "x_px", "y_px", "x_norm", "y_norm", "pupil", "text",
                "quality_flag", "is_onset_imputed", "is_order_imputed", "decode_provenance")
NO_SESSION <- "\001"  # events.csv without a session column: match the trial in any session

ekey <- function(p, s, t) paste(p, s, t, sep = "\r")

event_table <- function(folder) {
  t <- read_table(folder, "events.csv")
  if (is.null(t)) return(list(events = list(), n = 0))
  check_columns("events.csv", t$header, EVENT_COLS, "payload.")
  out <- list()
  for (n in seq_along(t$rows)) {
    row <- t$rows[[n]]; w <- paste0("events.csv line ", n + 1)
    for (col in c("participant", "trial", "event_type")) if (cell(row, col) == "") stop_conv(w, ": ", col, " is empty")
    s <- if ("session" %in% t$header) row$session else NO_SESSION
    k <- ekey(row$participant, s, row$trial)
    out[[k]] <- c(out[[k]], list(list(row = row, where = w)))
  }
  list(events = out, n = length(t$rows))
}

event_object <- function(index, row, w, areas) {
  e <- list(event_index = index, event_type = row$event_type)
  for (col in c("source_method", "screen_id")) e <- put(e, col, row, col, text_value, w)
  e["onset_ms"] <- list(if (cell(row, "onset_ms") != "") num_value(row$onset_ms, paste0(w, ", column onset_ms")) else JSON_NULL)
  e <- put(e, "is_onset_imputed", row, "is_onset_imputed", bool_value, w)
  e <- put(e, "is_order_imputed", row, "is_order_imputed", bool_value, w)
  for (col in c("duration_ms", "offset_ms")) e <- put(e, col, row, col, num_value, w)
  area <- NULL
  a_id <- cell(row, "area_id")
  if (!a_id %in% c("", NULL_TOKENS)) {
    area <- areas[[a_id]]
    if (is.null(area)) stop_conv(w, ": area ", a_id, " is not an area of the trial's display")
    e$area_id <- a_id
  } else if (a_id %in% NULL_TOKENS) e["area_id"] <- list(JSON_NULL)
  e <- put(e, "aoi_label", row, "aoi_label", text_value, w)
  for (col in c("option_id", "attribute_id")) {
    if (cell(row, col) != "") e[col] <- list(text_value(row[[col]], w))
    else if (!is.null(area) && !is.null(area[[col]]) && !is.na(area[[col]])) e[[col]] <- area[[col]]
  }
  e <- put(e, "decode_provenance", row, "decode_provenance", text_value, w)
  for (col in c("x_px", "y_px", "x_norm", "y_norm", "pupil")) e <- put(e, col, row, col, num_value, w)
  e <- put(e, "value_raw", row, "value_raw", text_value, w)
  e <- put(e, "value_numeric", row, "value_numeric", num_value, w)
  e <- put(e, "text", row, "text", text_value, w)
  e <- put(e, "quality_flag", row, "quality_flag", text_value, w)
  payload <- prefixed(row, "payload.")
  if (length(payload)) e$payload <- payload
  e
}

# ------------------------------------------------------------------ trials
TRIAL_COLS <- c("participant", "session", "trial", "trial_order", "trial_order_basis", "block_id", "condition",
                "display", "stimulus_id", "layout_variant", "task", "choice_option", "response",
                "response_type", "rt_ms", "rt_definition", "accuracy", "correct_option", "correct_response",
                "confidence", "outcome_value", "choice_quality_flag", "is_invalid", "invalid_reason",
                "trace_completeness", "timing", "note")

choice_object <- function(row, w, defaults, display_options) {
  c_ <- empty_object()
  if (cell(row, "choice_option") != "") {
    c_["option_id"] <- list(text_value(row$choice_option, w))
    if (!is.na(c_$option_id) && !is.null(display_options) && !c_$option_id %in% display_options) {
      stop_conv(w, ": choice_option ", c_$option_id, " is not an option of display ", cell(row, "display"))
    }
  }
  c_ <- put(c_, "response", row, "response", num_or_text, w)
  rtype <- cell(row, "response_type")
  if (rtype == "") {
    if (!is.null(c_$option_id) && !is.na(c_$option_id)) rtype <- "option"
    else if (!is.null(c_$response) && !is.na(c_$response)) {
      stop_conv(w, ": give response_type (option, rating, numeric, free_text, sequence, none, unknown)")
    } else rtype <- "none"
  }
  c_$response_type <- rtype
  c_ <- put(c_, "rt_ms", row, "rt_ms", num_value, w)
  if (cell(row, "rt_definition") != "") c_$rt_definition <- row$rt_definition
  else if (!is.null(defaults$rt_definition) && !is.null(c_$rt_ms)) c_$rt_definition <- defaults$rt_definition
  c_ <- put(c_, "accuracy", row, "accuracy", num_or_text, w)
  if (is.character(c_$accuracy)) c_$accuracy <- bool_value(c_$accuracy, paste0(w, ", column accuracy"))
  c_ <- put(c_, "correct_option_id", row, "correct_option", text_value, w)
  c_ <- put(c_, "correct_response", row, "correct_response", num_or_text, w)
  c_ <- put(c_, "confidence", row, "confidence", num_value, w)
  c_ <- put(c_, "outcome_value", row, "outcome_value", num_or_text, w)
  c_ <- put(c_, "quality_flag", row, "choice_quality_flag", text_value, w)
  if (!is.null(c_$option_id)) c_$decode_provenance <- "source"
  payload <- prefixed(row, "choice_payload.")
  if (length(payload)) c_$payload <- payload
  c_
}

value_as_text <- function(v) {
  if (is.logical(v)) return(tolower(as.character(v)))
  if (is.numeric(v)) return(format_number(v))
  v
}
format_number <- function(v) {
  if (v == round(v) && abs(v) < 1e15) return(format(v, scientific = FALSE))
  as.character(v)
}

csv_to_study <- function(tables, output) {
  s <- study_info(tables); info <- s$info; defaults <- s$defaults
  d <- read_displays(tables); disp <- d$displays; attributes <- d$attributes
  people <- participant_table(tables)
  ev <- event_table(tables); events <- ev$events
  t <- read_table(tables, "trials.csv", required = TRUE)
  check_columns("trials.csv", t$header, TRIAL_COLS, c("factor.", "source.", "measure.", "choice_payload."))
  rows <- t$rows
  if (!length(rows)) stop_conv("trials.csv has no rows")

  order_p <- character(0); sessions <- list(); trials_of <- list()
  for (n in seq_along(rows)) {
    row <- rows[[n]]; w <- paste0("trials.csv line ", n + 1)
    rows[[n]]$.where <- w
    if (cell(row, "participant") == "" || cell(row, "trial") == "") stop_conv(w, ": participant and trial are required")
    p <- row$participant; ss <- cell(row, "session")
    if (!p %in% order_p) { order_p <- c(order_p, p); sessions[[p]] <- character(0) }
    if (!ss %in% sessions[[p]]) sessions[[p]] <- c(sessions[[p]], ss)
    k <- paste(p, ss, sep = "\r")
    trials_of[[k]] <- c(trials_of[[k]], n)
  }
  unknown <- setdiff(names(people), order_p)
  if (length(unknown)) stop_conv("participants.csv: participant(s) without trials: ", paste(head(unknown, 5), collapse = ", "))

  used <- list()
  for (row in rows) {
    dd <- cell(row, "display")
    if (dd != "") {
      if (is.null(disp[[dd]])) stop_conv("trials.csv: display ", dd, " is not in options.csv or areas.csv")
      used[[dd]] <- if (is.null(used[[dd]])) 1 else used[[dd]] + 1
    }
  }
  layouts <- list()
  for (dd in names(disp)) {
    if (!is.null(used[[dd]]) && used[[dd]] > 1) layouts[[length(layouts) + 1]] <- c(list(layout_id = dd), display_content(disp[[dd]], attributes))
  }

  # trial_order: column, else position in the participant's rows (all sessions)
  orders <- rep(NA_real_, length(rows))
  part_of <- vapply(rows, function(r) r$participant, "")
  for (p in order_p) {
    idx <- which(part_of == p)
    for (i in seq_along(idx)) {
      row <- rows[[idx[i]]]
      orders[idx[i]] <- if (cell(row, "trial_order") != "") int_value(row$trial_order, paste0(row$.where, ", column trial_order")) else i
    }
  }
  width <- max(3, nchar(format_number(max(orders, na.rm = TRUE))))
  basis_default <- if (!is.null(defaults$trial_order_basis)) defaults$trial_order_basis else
    if ("trial_order" %in% t$header) "presentation" else "source_index"
  pwidth <- max(3, nchar(as.character(length(order_p))))

  used_events <- character(0); participants <- list(); n_trials <- 0
  for (pi in seq_along(order_p)) {
    p <- order_p[pi]
    po <- participant_object(sprintf("P%0*d", pwidth, pi), p, people[[p]])
    po$sessions <- list()
    seen_ids <- character(0)  # trial_id is unique within the participant
    for (si in seq_along(sessions[[p]])) {
      ss <- sessions[[p]][si]
      idx <- trials_of[[paste(p, ss, sep = "\r")]]
      idx <- idx[order(is.na(orders[idx]), ifelse(is.na(orders[idx]), 0, orders[idx]))]
      trials <- list()
      for (j in idx) {
        row <- rows[[j]]; w <- row$.where; row$.where <- NULL
        t_order <- orders[j]
        tid <- sprintf("T%0*d", width, if (is.na(t_order)) length(trials) + 1 else t_order)
        if (tid %in% seen_ids) stop_conv(w, ": trial_order ", t_order, " appears twice for participant ", p)
        seen_ids <- c(seen_ids, tid)
        tr <- list(trial_id = tid, source_trial_id = row$trial)
        tr["trial_order"] <- list(if (is.na(t_order)) JSON_NULL else t_order)
        tr$trial_order_basis <- if (cell(row, "trial_order_basis") != "") row$trial_order_basis else basis_default
        tr <- put(tr, "block_id", row, "block_id", text_value, w)
        tr <- put(tr, "condition", row, "condition", text_value, w)
        factors <- prefixed(row, "factor.")
        if (length(factors)) tr$factors <- factors
        if (cell(row, "timing") != "") tr$timing <- row$timing
        tr$is_invalid_trial <- if (cell(row, "is_invalid") != "") bool_value(row$is_invalid, w) else FALSE
        tr <- put(tr, "invalid_reason", row, "invalid_reason", text_value, w)
        tc <- if (cell(row, "trace_completeness") != "") row$trace_completeness else defaults$trace_completeness
        if (!is.null(tc)) tr$trace_completeness <- tc
        dsp <- empty_object(); areas <- list(); options <- NULL
        dd <- cell(row, "display")
        if (dd != "") {
          content <- display_content(disp[[dd]], attributes)
          if (used[[dd]] > 1) dsp$layout_id <- dd else dsp <- c(dsp, content)
          for (a in content$areas) areas[[a$area_id]] <- a
          options <- vapply(content$options, function(o) o$option_id, "")
        }
        dsp <- put(dsp, "layout_variant", row, "layout_variant", text_value, w)
        task <- if (cell(row, "task") != "") row$task else defaults$task
        if (!is.null(task)) dsp$task <- task
        dsp <- put(dsp, "stimulus_id", row, "stimulus_id", text_value, w)
        tr$display <- dsp
        choice <- choice_object(row, w, defaults, options)
        k <- ekey(p, ss, row$trial)
        if (is.null(events[[k]]) && !is.null(events[[ekey(p, NO_SESSION, row$trial)]])) k <- ekey(p, NO_SESSION, row$trial)
        trace <- list()
        for (i in seq_along(events[[k]])) trace[[i]] <- event_object(i, events[[k]][[i]]$row, events[[k]][[i]]$where, areas)
        used_events <- c(used_events, k)
        n_choice <- sum(vapply(trace, function(e) e$event_type == "choice", logical(1)))
        if (n_choice > 1) stop_conv(w, ": events.csv has ", n_choice, " choice events for this trial (at most 1)")
        if (n_choice == 0 && !choice$response_type %in% c("none", "unknown")) {
          e <- list(event_index = length(trace) + 1, event_type = "choice")
          e["onset_ms"] <- list(if (is.null(choice$rt_ms)) JSON_NULL else choice$rt_ms)
          if (!is.null(choice$option_id) && !is.na(choice$option_id)) e$option_id <- choice$option_id
          if (!is.null(choice$response) && !(length(choice$response) == 1 && is.na(choice$response))) {
            e$value_raw <- value_as_text(choice$response)
          }
          trace[[length(trace) + 1]] <- e
        }
        tr$trace <- trace
        measures <- prefixed(row, "measure.")
        if (length(measures)) tr$process_summary <- list(provenance = "source", measures = measures)
        tr$choice <- choice
        tr <- put(tr, "note", row, "note", text_value, w)
        source <- prefixed(row, "source.")
        if (length(source)) tr$source <- source
        trials[[length(trials) + 1]] <- tr
      }
      po$sessions[[si]] <- list(session_id = paste0("S", si), trials = trials)
      n_trials <- n_trials + length(trials)
    }
    participants[[pi]] <- po
  }
  orphans <- setdiff(names(events), used_events)
  if (length(orphans)) {
    parts <- strsplit(orphans[1], "\r", fixed = TRUE)[[1]]
    stop_conv("events.csv: ", length(orphans), " trial(s) not in trials.csv, for example participant ",
              parts[1], ", trial ", parts[3])
  }

  info$n_participants <- length(participants)
  info$n_trials <- n_trials
  keys <- c("study_id", "title", "citation", "doi_or_url", "description", "task_domain", "task_structure",
            "methods", "source_tool", "n_participants", "n_trials", "license", "source_license", "data_url",
            "sharing_status", "ethics_statement", "contact", "timing", "time_zero", "time_zero_basis",
            "acquisition", "keywords", "missing_data", "note")
  info <- info[keys[keys %in% names(info)]]
  study <- list(schema_version = SCHEMA_VERSION, study_info = info)
  if (length(layouts)) study$layouts <- layouts
  study$participants <- participants

  json <- jsonlite::toJSON(study, auto_unbox = TRUE, null = "null", na = "null", digits = NA, pretty = TRUE)
  validate_study(json)
  dir.create(dirname(normalizePath(output, mustWork = FALSE)), recursive = TRUE, showWarnings = FALSE)
  writeLines(json, output, useBytes = TRUE)
  message(sprintf("wrote %s: %d participants, %d trials, %d process events", output, length(participants), n_trials, ev$n))
  invisible(study)
}

validate_study <- function(json) {
  here <- tryCatch(dirname(normalizePath(sys.frame(1)$ofile)), error = function(e) getwd())
  candidates <- c(file.path(here, "study.schema.json"), file.path(here, "..", "site", "schema", "study.schema.json"),
                  "study.schema.json")
  path <- candidates[file.exists(candidates)][1]
  if (!requireNamespace("jsonvalidate", quietly = TRUE) || is.na(path)) {
    message("note: the result was not checked against the schema. Run tools/check_study.py, ",
            "or install the R package jsonvalidate and put study.schema.json next to this script.")
    return(invisible(TRUE))
  }
  ok <- jsonvalidate::json_validate(json, path, engine = "ajv", verbose = TRUE, error = FALSE)
  if (!ok) {
    errs <- attr(ok, "errors")
    stop_conv("the result does not validate against the schema:\n",
              paste(utils::head(paste0("  ", errs$instancePath, ": ", errs$message), 20), collapse = "\n"))
  }
  message("the result validates against the schema")
}

if (!interactive() && sys.nframe() == 0) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) != 2) {
    message("Usage: Rscript csv_to_study.R TABLES_FOLDER OUTPUT_JSON")
    quit(status = 2)
  }
  result <- tryCatch(csv_to_study(args[1], args[2]), error = function(e) { message("error: ", conditionMessage(e)); NULL })
  if (is.null(result)) quit(status = 1)
}
