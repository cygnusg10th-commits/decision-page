---
name: decide
description: Collect every pending decision (from you and your subagents) into one HTML decision page — description, images, 2-4 options with the recommended one first, a note box, and a Collect button — and open it in the browser. When the user pastes the collected text back, record it and apply it. Run only when the user types /decide.
disable-model-invocation: true
argument-hint: "[empty = collect newest decision files | json paths | record | embed]"
---

# Decision page

Tool: `python "<this skill's base directory>/decision_page.py"` (shown above as "Base directory for this skill"). Python 3.8+, no packages needed.

## 1. `/decide` with no arguments
1. In the current project, run the tool with `--check` to see whether there are decision files (`decision_*_MMDD.json` or `결정_*_MMDD.json` in `./decisions`, `./design` or `.`; the newest date suffix is collected).
2. If there are none: look at this conversation for things the user still has to decide. If there are any, write a decision file (section 2). If not, answer "Nothing to decide."
3. If there are: run the tool without `--check` to open the page. Tell the user how many items and the absolute path of the HTML.
4. If the user is on another device (phone, another computer), add `--embed` so the images are inside the HTML and send or share that one file.

## 2. Writing a decision file
`<project>/decisions/decision_<topic>_<MMDD>.json`:
```json
{"title": "Topic",
 "items": [{"group": "Who asks / area",
            "title": "One-line question",
            "desc": "What to decide, why, and where it is used.",
            "images": [["mockups/a.png", "Option A"], ["mockups/b.png", "Option B"]],
            "options": ["(recommended) A: ...", "B: ..."],
            "sheet": "mockups/all.png"}]}
```
- 2-4 options. Put the recommended option first and start it with `(recommended)`.
- If the choice depends on how something looks, include the image. Image paths: absolute, relative to the JSON, or http(s).
- Each option must be a complete answer that someone can act on without reading the rest of the conversation.
- Check with `--check` and fix any error before opening the page.
- Subagents only write their own JSON and run `--check`; the main session opens one page for all of them (same date suffix = collected together).

## 3. `/decide record` or when the user pastes the collected text
- Copy the pasted text verbatim into the project's handover/notes file (README, NOTES, START_HERE, etc. — whatever the project uses) with the date.
- Items marked "(not chosen)": use the note if there is one; otherwise ask again later. Write down how you interpreted each note.
- Then carry the decisions into the work (update briefs for subagents, continue the blocked tasks).
