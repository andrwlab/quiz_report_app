# Updating Quiz Status from a shared Drive folder

The `google_drive_folder` backend is opt-in. The current `google_sheets` backend remains available. The original report generator on `main` is unaffected.

## Format confirmed with the supplied source

- Import only tabs named `Week N`. All other tabs are ignored, as approved by the user.
- Subjects are section headings immediately before a table header with `Grade`, `Quiz #`, `No Attempts`, `Low Scores`.
- Grade cells may be merged vertically: a following quiz row inherits the grade until the next subject section.
- `No Attempts` maps to Pending; `Low Scores` maps to Low Score. Codes are preserved literally, including their academic-year prefixes and internal spacing. Weeks come from tab names.
- Explicit source separators are commas, semicolons, newlines and standalone `and` / `y`. Score annotations are removed from student labels. Free-text notes, merged names and misspellings are not guessed.
- Accents, capitalization and periods are normalized. A first name, surname or initial abbreviation must uniquely identify one official student within the grade. Combined grades such as G9 search both official sections. Ambiguous names are omitted and listed for review; valid records still publish.

`Students` contains the published roster with Student Number, Student Name, Group. When present, `Roster Import` stages a replacement roster with the same headers. A staged roster is published together with its complete validated quizzes; it never changes the identities in the last successful snapshot by itself. `Aliases` provides approved mappings with headers Grade, Subject, Report Name, Student Number. Subject is optional; blank means the alias applies across that grade. Use aliases only for one actual student, never to turn a prose note or multiple merged names into one identity.

## One-time configuration

1. Enable Google Drive API in the service account's Google Cloud project.
2. Share the update folder with the existing service-account email as **Reader**. Professors who replace the source file need **Editor** on the folder.
3. Give that service account **Editor** on the private publication spreadsheet. It atomically updates Students, Quizzes and Publication; it never edits or deletes the uploaded Excel or the staged roster.
4. In Secrets of the **Quiz Status** app, set these top-level keys before `[gcp_service_account]`:

```toml
SABIS_STORAGE = "google_drive_folder"
SABIS_SPREADSHEET_ID = "PRIVATE_SPREADSHEET_ID"
QUIZ_SOURCE_FOLDER_ID = "PRIVATE_FOLDER_ID"
```

Keep the existing service-account section. No real IDs, student data or credentials belong in GitHub. The broader Sheets OAuth scope is selected only for the opt-in Drive backend; the existing Sheets backend remains read-only.

The backend checks updates at most once every 60 seconds, when the Streamlit interface runs again (search, filter or reload). It does not run a separate scheduled job while the app is idle or asleep. Changing, replacing or deleting a file is detected by folder contents, file ID and MD5 checksum; the filename can change.

## Publication guarantees

The folder must contain exactly one `.xlsx` file. The backend validates every weekly identity and status before writing. It omits unresolved identities and rows, collapses exact duplicates, and excludes both states of a conflicting quiz while publishing the remaining valid records. File checksum, staged roster, aliases and corrections are rechecked before publication to detect changes during import. Only then does one atomic Google Sheets batch replace Students, Quizzes and publication metadata. Student Numbers remain text. A source hash avoids reprocessing an unchanged version. A publication with no Pending or Low Score records is permitted only when the workbook contains actual valid weekly quizzes.

An empty folder, two XLSX files, invalid names, failed permissions or an incomplete upload keeps the last successful snapshot. After a Streamlit restart, the persistent Quizzes tab is the fallback, so replacing/deleting the Excel cannot erase the last valid published data. Apps show an update-unavailable notice while using that fallback. The date is taken from successful publication metadata in the Drive backend.

## Source review before activation

Review cases in the private `Import Review` tab. Fix the source, stage an updated official roster, or add confirmed one-student mappings in Aliases. Ambiguous names require explicit source initials or a confirmed mapping; the importer never chooses from prior quiz history.

Optional `Cell Corrections` uses headers Term, Week, Subject, Grade, Quiz Code, Status, Source Text, Student Numbers, Action. An exact source-cell match may map a confirmed list of comma-separated numbers (`Map students`, or `Map students with review` when omitted identities still need review), or ignore a confirmed explanatory note (`Ignore note`, with no numbers). All listed students must belong to the source grade. Corrections are scoped to the term and exact original cell, so a T1 correction cannot affect T2. The term comes from the filename (for example `SDPReport-T2.xlsx`) or the first heading cell; a disagreement blocks import. A new term can contain just one valid Week N tab and replaces the previous term completely.

Keep the hosted app on `google_sheets` until source validation and folder access succeed. Unreadable files, no valid weekly structure, conflicting terms, folder/access errors and invalid roster/configuration preserve the last active Students and Quizzes together, including after a restart. Row-level issues publish the rest with review metadata.

## Tests

Run `python -m unittest discover -s tests -v`. Synthetic fixtures verify merged-grade reading, exact quiz codes, names and scores, approved aliases, ambiguous/missing identities, formula rejection, empty and duplicate uploads, stable-version checks, atomic publication and restart fallback. No real student identities are stored in test fixtures.

## Review indicator

Publication metadata stores Review count, Review students (JSON Student Numbers), and Review all. The public page shows **Pending review** below the update date in #ED6D83 whenever Review count is positive. Affected students show **Data pending review** and cannot show the green up-to-date confirmation, including when all their known records are empty or filtered out. Unknown names affect the source grade conservatively; errors without a grade affect all students. Confirmed ambiguous omissions retain their candidate scope. Clean subsequent imports clear the indicator. Metadata is read by both backends and persists with the local last-good snapshot; review details stay in the private spreadsheet.

## Qualified name abbreviations

A complete first name paired with a surname initial or a surname prefix of at least three letters can appear in either order. Matching normalizes accents, letter case and periods; score annotations do not form part of the name. For example, a synthetic roster entry `Alpha, Demo` accepts `Demo Alp`, `Alp Demo`, `Demo A.` and `D. Alpha`. Each combination must identify exactly one student within the grade. Repeated bare first names, prefix collisions and misspellings remain in review. Import fingerprints include the parser version, so a matching-rule update revalidates an unchanged source file.
