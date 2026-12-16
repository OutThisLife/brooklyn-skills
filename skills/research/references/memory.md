# Shared private research

Run from the research skill directory. The library lives at `~/Research`
or the directory selected by `RESEARCH_HOME`. Keep it outside repositories.
On POSIX systems the helper creates private directories and notes and
serializes concurrent writers. The generated index is disposable. Store
findings in individual Markdown files.

```sh
python3 scripts/library.py find 'retry' 'header'
python3 scripts/library.py save topics 'Retry policy' <<'NOTE'
Question and decision
Primary links, exact version, page or lines and date checked
Evidence, confidence, competing explanations and limitations
Search terms, exclusions and what would change the conclusion
NOTE
```

Search matches all terms, case-insensitively. Read relevant files and
reopen primary sources. On a repeat investigation, check for newer work,
changed versions, corrections and contradictions. Record what changed and
link to the older note. Avoid duplicate records for unchanged findings.

Use `topics` for syntheses, `papers` for study notes, `evidence` for checks
and `sources` for reusable upstream implementations and provenance. Use a
stable DOI, versioned arXiv link or commit permalink. Preserve search dates
and separate findings from assumptions. A saved note is a pointer to evidence.

For continuing investigations, keep the decision, essential dependencies
and strongest evidence together. Note which approaches failed, why, and
what new evidence would warrant revisiting each one. On resumption, start
with the unresolved step most likely to change the conclusion. Reuse an
existing project record by linking to it instead of maintaining two copies.

Only save substantial findings when writing is authorized. Skip writes for
read-only work. Keep private projects separate with a project-specific
RESEARCH_HOME when needed. Never store secrets, raw confidential records
or restricted source material. Never submit private notes to public indexes.
Use `python3 scripts/library.py index` to refresh after manual changes.
