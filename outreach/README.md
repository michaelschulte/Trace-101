# Outreach

Invitations to contribute datasets to Trace-101. Not part of the website or of the ZIP download.

| File | What it is |
|---|---|
| `shortlist.html` | The 50 people we invite first, ranked by priority and by how they are connected to Michael or Dirk. Open it in a browser. Built by `Trace101_Backend/scripts/build_shortlist.py`. |
| `letter_template.txt` | The serial letter. Fields in `{braces}` are filled per person. |
| `make_letters.py` | Fills the template for everyone on the shortlist. |
| `recipients.csv` | Output: one row per person, with all merge fields and the finished `subject` and `body`. |
| `letters.md` | Output: all letters one after another, to proofread. |
| `titles.json` | Full paper titles, looked up once from Crossref and OSF (the shortlist shortens them). |
| `invitation_email.md` | A general invitation for people not on the shortlist. |

## Sending the serial letter

1. Rebuild the letters after any change to the shortlist or the template:
   `python3 outreach/make_letters.py`
2. Proofread `letters.md`. Each letter that needs attention has a **Check** line:
   - *no address*: find an address first (21 people);
   - *name match*: the connection is based on the name only, check that it is the right person;
   - *already converted*: we already have the study in `studies/`; ask the person to review and co-author it instead;
   - *check the salutation*: people we do not know personally get "Dear Dr. <family name>"; correct the title or double family names (for example Hadian Rasanan).
3. Make corrections in `recipients.csv` (columns `salutation`, `work`, `request`, `body`), or change the template and rebuild. Hand edits are lost when the script runs again.
4. Send with any mail-merge tool, using the columns `email`, `subject` and `body`:
   - **Gmail**: a mail-merge add-on (for example YAMM): import `recipients.csv` into a Google Sheet, write a draft with `{{subject}}` and `{{body}}`.
   - **Outlook / Word**: Mailings › Select Recipients › Use an Existing List › `recipients.csv`; insert the `body` field; Finish & Merge › Send Email Messages, with `email` as the address and the subject line from the template.
   - **Thunderbird**: the add-on "Mail Merge", source `recipients.csv`, with `{{email}}`, `{{subject}}` and `{{body}}`.
   Send each letter from the account of the person in `signed_by` (Michael or Dirk).
5. Merge the `betaphase` branch into `main` before sending: the guide linked in the letter is the live page.
