# decision-page — answer your AI agents' questions in one page

[한국어](README.ko.md)

**When you run many AI agents from the terminal, you become the bottleneck.**
Each agent stops and asks a question. The questions arrive one at a time, mixed in with logs. Some need you to compare pictures. Meanwhile the other agents wait.

`decision-page` turns that into a batch:

1. Agents (and subagents) **write their open questions to small JSON files** instead of stopping the conversation.
2. You type **`/decide`** in Claude Code. Every pending question opens as **one HTML page**: description, images side by side, 2–4 options with the recommended one first, and a note box.
3. You pick (or press **Pick all recommended** and change only what you disagree with), press **Collect → Copy**, and paste the text back into the chat.
4. Claude records the decisions and passes them on to the agents.

![English example](docs/screenshot_en.png)

## Good for

- **Parallel agents / subagents.** Several workers each need a yes/no or A/B, and you want to answer them all at once.
- **Visual choices.** Mockups, figures, chart styles, logos. You see the options side by side before you choose.
- **Approval gates.** "Approve these 12 drafts / fix these 3", with a note for each fix.
- **Answering away from your desk.** `--embed` puts the images inside a single HTML file that you can open on a phone or another computer.
- **Keeping a record.** The collected text is plain and numbered, so it can be pasted into your notes or handover file as is.

It is less useful for a single quick question. Claude Code's built-in question prompt is faster for that (see below).

## How it compares to what Claude Code already has

Checked with Claude Code 2.1.339:

| | Built-in question prompt (`AskUserQuestion` tool) | `decision-page` |
|---|---|---|
| Where | In the terminal, during the turn | Browser page (any device with `--embed`) |
| Size | 1–4 questions per prompt | Any number, grouped by agent or area |
| Who asks | The current session | Any number of agents/sessions, collected from files |
| Images | Text/ASCII previews | Real images (PNG, SVG, JPG), click to enlarge |
| Notes | "Other" free text | A note box on every item |
| Timing | The agent waits for your answer now | Agents write questions and keep working on other things; you answer when you're ready |
| Record | Stays in the chat | Numbered text you paste into your notes |

Claude Code does not have a built-in command that collects pending questions from many agents into one page. That gap is what this tool fills.

## Install

Python 3.8+ only, no packages.

```bash
git clone https://github.com/cygnusg10th-commits/decision-page
cd decision-page
python install.py              # installs /decide and /결정 for all your projects
# python install.py --lang en  # only /decide
# python install.py --project path/to/repo   # into that repo's .claude/skills (share with your team)
```

Open a new Claude Code session and type `/decide`.

## Tell your agents to use it

Add this to your project's `CLAUDE.md` (or to each subagent's brief):

```markdown
## Asking the user
When you need the user to decide something, do not stop to ask in the chat.
Write decisions/decision_<topic>_<MMDD>.json (format: see the /decide skill),
put the recommended option first with "(recommended)", include images for visual choices,
run `python <path>/decision_page.py <your json> --check`, report the JSON path, and continue other work.
The main session collects all decision files into one page with /decide.
```

## Decision file

`decisions/decision_<topic>_<MMDD>.json` (`결정_<topic>_<MMDD>.json` gives a Korean page):

```json
{
  "title": "Landing page — agent questions",
  "items": [
    {"group": "Design (design agent)",
     "title": "Hero layout",
     "desc": "The design agent made two layouts. It will build the rest of the page in the one you pick.",
     "images": [["img/hero_a.svg", "A"], ["img/hero_b.svg", "B"]],
     "options": ["(recommended) A: picture left, text right", "B: text over full-width picture"]}
  ]
}
```

- `options`: 2–4. Start the recommended one with `(recommended)` or `(추천)`.
- `images`: absolute paths, paths relative to the JSON file, or http(s) URLs. `sheet` (optional) is a link to a larger overview image.
- Files that share the newest date suffix are collected together, so all of today's questions from every agent land on one page.

See [`examples/`](examples/).

## Command line

```bash
python decision_page.py                    # newest decision files in ./decisions, ./design or .
python decision_page.py a.json b.json      # these files
  --out page.html    output path (default: ./preview/ if it exists, else next to the first JSON)
  --title "..."      page title
  --lang en|ko       page language (default: from file names, then system locale)
  --embed            put the images inside the HTML (single file, works on other devices)
  --check            validate only (2-4 options, titles, image files exist)
  --no-open          don't open a browser
```

What you paste back looks like this:

```
[Landing page — agent questions]
1. Hero layout: (recommended) A: picture left, text right / note: make the button bigger
2. Main button color: (recommended) Blue
3. Sign-up rate limit: 20 per IP per hour
4. 3 flaky end-to-end tests: (recommended) Fix now
```

## Privacy

The page is a local HTML file. Nothing is uploaded. With `--embed`, the images are copied into the HTML file, so check what is in the file before you share it.

## License

MIT
