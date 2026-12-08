#!/usr/bin/env python3
"""Install the /decide (English) and/or /결정 (Korean) skill for Claude Code.

  python install.py                 both skills, for all your projects (~/.claude/skills)
  python install.py --lang en       only /decide
  python install.py --lang ko       only /결정
  python install.py --project DIR   install into DIR/.claude/skills (share with your team via git)
"""
import argparse
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = {"en": "decide", "ko": "결정"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", choices=("en", "ko", "both"), default="both")
    ap.add_argument("--project", help="project folder (default: your user folder, all projects)")
    a = ap.parse_args()
    root = (Path(a.project).resolve() if a.project else Path.home()) / ".claude" / "skills"
    for lang in (("en", "ko") if a.lang == "both" else (a.lang,)):
        name = SKILLS[lang]
        dst = root / name
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERE / "skills" / name / "SKILL.md", dst / "SKILL.md")
        shutil.copy2(HERE / "decision_page.py", dst / "decision_page.py")
        print(f"installed /{name} -> {dst}")
    print("Restart Claude Code (or open a new session), then type /decide or /결정.")


if __name__ == "__main__":
    main()
