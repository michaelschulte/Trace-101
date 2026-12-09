Fictional example data for the Trace-101 converter. Not a real study.
choices.csv: subj (subject number), trial (1, 2 in order of presentation),
  problem (gamble pair, see problems.csv), choice (A or B), rt (ms from the
  onset of the board to the click), age, sex (f, m), excluded (1 = excluded
  by the authors for failing the attention check).
acquisitions.csv: one row per opening of a box: box (A/B = gamble,
  o = outcome, p = probability), onset (ms from the onset of the board),
  duration (ms).
problems.csv: gamble A pays a_outcome with a_probability, otherwise 0;
  likewise gamble B.
