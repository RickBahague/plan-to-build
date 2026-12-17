# tagdigest — Goal

<!-- Example only: a small invented project. Don't copy its requirements or answers
     into a real goal.md; the interview draws those out of the user. -->

## Purpose
"I tag my notes with `#garden`, `#ideas` and so on, but I can never find them again."
One person with a folder of Markdown notes wants a single page that lists every note
under each tag, rebuilt whenever they like.

## What it covers
### 1. The index
Every `#tag` in every note, grouped into one `INDEX.md`.
### 2. Link check (optional)
A report of external links in the notes that no longer answer.

## Requirements
1. **Every note.** Every `*.md` file below the folder is read, except `INDEX.md` and hidden folders.
2. **Tag syntax.** A tag is `#` followed by letters, digits, `-` or `_`, at a word
   boundary, outside code. `#Ideas` and `#ideas` are the same tag.
3. **Index.** `INDEX.md` lists tags A–Z, and under each tag its notes A–Z as relative links.
4. **Bad input.** A file that isn't valid UTF-8 is skipped and named on stderr; an empty
   folder gives an index that says "No tags found". Neither is an error.
5. **Read-only notes.** No file other than `INDEX.md` is created, changed or deleted.
6. **No installs.** It runs with Python 3 alone: `python3 -m tagdigest <folder>`.
7. **Link check.** With `--check-links`, each external link is checked once, at most 50
   per run, and unreachable ones are listed in an *Unreachable links* section.

## Output and delivery (decided)
- Format: one Markdown file, `INDEX.md`, in the notes folder [ANSWER]
- Where it runs / how it's delivered: on the user's own machine, run by hand [ANSWER]

## Out of scope (for now)
- Scheduling (cron, launchd): the user sets that up if they want it.
- Editing notes, renaming tags, or any web interface.
- Folders of more than a few thousand notes.

## Open questions
- Should `#Ideas` and `#ideas` be one tag? [ANSWER] Yes, case-folded.
- Should tags inside code samples count? [ANSWER] No.
