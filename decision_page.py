#!/usr/bin/env python3
"""decision-page: turn a pile of pending decisions into one HTML page you can answer in a minute.

When you run many AI agents (Claude Code subagents, parallel sessions) from a terminal,
the bottleneck becomes YOU: every agent stops to ask something, one question at a time.
Agents write their open questions as small JSON files instead; this script collects them
into a single page with descriptions, images, 2-4 options (recommended first), a note box,
and a [Collect] button. You pick, copy the collected text, and paste it back into the chat.

Usage
  python decision_page.py                      collect the newest decision files in ./decisions, ./design or .
  python decision_page.py a.json b.json        build a page from these files
  options: --out page.html  --title "..."  --lang en|ko  --embed  --check  --no-open

Decision file (decision_<topic>_<MMDD>.json or 결정_<topic>_<MMDD>.json):
{
  "title": "Landing page review",
  "items": [
    {"group": "Design",
     "title": "Hero image",
     "desc": "What to decide and why. Where it is used.",
     "images": [["mockups/a.png", "Option A"], ["mockups/b.png", "Option B"]],
     "options": ["(recommended) A: photo", "B: illustration"],
     "sheet": "mockups/all.png"}
  ]
}
Image paths may be absolute, relative to the JSON file, or http(s) URLs.
License: MIT
"""
import argparse
import base64
import html
import json
import locale
import mimetypes
import re
import sys
import webbrowser
from pathlib import Path

PATTERNS = ("decision_*.json", "결정_*.json")
SEARCH_DIRS = ("decisions", "design", ".")
REC_MARKS = ("(recommended)", "(추천)")

TEXT = {
    "en": {"head": "Decisions to make", "note": "Pick an option for each item (add a note if needed), then press <b>Collect</b> and <b>Copy</b>, and paste the text into your chat. Click an image to enlarge it (click again to zoom in or out; Ctrl+wheel or +/− to change size).",
           "missing": "file not found", "note_ph": "Note (optional)", "sheet": "Full sheet", "collect": "Collect", "copy": "Copy",
           "rec_all": "Pick all recommended", "none": "(not chosen)", "memo": "note", "done": "decided", "collect_h": "Collect decisions",
           "copied": "Copied", "copy_fail": "Copy blocked - select the text and copy it by hand", "other": "Other",
           "fit": "Fit", "close": "Close"},
    "ko": {"head": "정할 것", "note": "항목마다 고르고 필요하면 메모를 적은 뒤, 맨 아래 <b>[결정 모으기]</b> → <b>[복사]</b>로 대화창에 붙여 주세요. 그림을 누르면 크게 볼 수 있습니다(다시 누르면 확대/맞춤, Ctrl+휠이나 +/− 로 배율).",
           "missing": "파일 없음", "note_ph": "메모(선택)", "sheet": "전체 시트", "collect": "결정 모으기", "copy": "복사",
           "rec_all": "추천 안 모두 고르기", "none": "(고르지 않음)", "memo": "메모", "done": "고름", "collect_h": "결정 모으기",
           "copied": "복사했습니다", "copy_fail": "복사가 막혔습니다 — 글을 직접 골라 복사해 주세요", "other": "기타",
           "fit": "화면 맞춤", "close": "닫기"},
}

CSS = """:root{color-scheme:light dark}
body{font-family:system-ui,-apple-system,"Segoe UI","Malgun Gothic","Apple SD Gothic Neo",sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;line-height:1.55}
h1{font-size:22px;border-bottom:2px solid currentColor;padding-bottom:6px}h2{font-size:18px;margin-top:34px;background:rgba(120,140,170,.15);padding:6px 10px}
.q{border:1px solid rgba(128,128,128,.45);border-radius:6px;padding:12px 16px;margin:14px 0}.q.ok{border-left:5px solid #2e7d32}.q h3{margin:0 0 4px;font-size:16px}.d{opacity:.85;margin:4px 0 10px;white-space:pre-line}
.imgs{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-end}.imgs figure{margin:0;text-align:center}.imgs img{max-height:230px;max-width:min(340px,100%);border:1px solid #ddd;background:#fff;cursor:zoom-in}
figcaption{font-size:13px;opacity:.8}.opt{margin-top:10px;display:flex;flex-wrap:wrap;gap:6px 18px}.opt label{cursor:pointer}.rec{font-weight:600}
textarea{width:100%;box-sizing:border-box;height:46px;margin-top:6px;font:inherit}.sheet{font-size:13px}
.note{background:rgba(255,200,60,.15);border:1px solid rgba(220,170,40,.6);padding:8px 12px;border-radius:6px}.miss{color:#c62828}
#bar{position:sticky;top:0;background:Canvas;padding:6px 0;z-index:1;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#out{width:100%;height:220px}button{font-size:15px;padding:6px 16px;margin:4px 0;cursor:pointer}#msg{font-size:13px}
#lb{position:fixed;inset:0;background:#222;z-index:9;display:none;flex-direction:column}#lb.on{display:flex}
#lbbar{display:flex;gap:6px;padding:6px;flex-wrap:wrap;align-items:center;color:#fff}#lbbar button{margin:0;min-width:44px;min-height:40px}#lbcap{flex:1;font-size:14px}
#lbbox{flex:1;overflow:auto;-webkit-overflow-scrolling:touch;touch-action:pan-x pan-y pinch-zoom}#lbimg{display:block;margin:0 auto;background:#fff;cursor:zoom-in}"""

JS = """const T=%s;
function upd(){const qs=[...document.querySelectorAll('.q')];let k=0;qs.forEach(q=>{const ok=!!q.querySelector('input:checked');q.classList.toggle('ok',ok);if(ok)k++;});document.getElementById('cnt').textContent=k+' / '+qs.length+' '+T.done;}
function recAll(){document.querySelectorAll('.q').forEach(q=>{if(q.querySelector('input:checked'))return;const r=q.querySelector('input[data-rec]');if(r)r.checked=true;});upd();}
function collect(){let s=['['+document.title+']'];document.querySelectorAll('.q').forEach(q=>{const r=q.querySelector('input:checked');const m=q.querySelector('textarea').value.trim();s.push(q.dataset.n+'. '+q.dataset.t+': '+(r?r.value:T.none)+(m?' / '+T.memo+': '+m:''));});const o=document.getElementById('out');o.value=s.join('\\n');return o;}
async function copyOut(){const o=collect();try{await navigator.clipboard.writeText(o.value);msg(T.copied);}catch(e){o.focus();o.select();try{document.execCommand('copy')?msg(T.copied):msg(T.copy_fail);}catch(e2){msg(T.copy_fail);}}}
function msg(t){document.getElementById('msg').textContent=t;}
document.addEventListener('change',upd);upd();
let Z=1;const lb=document.getElementById('lb'),li=document.getElementById('lbimg'),bx=document.getElementById('lbbox');
function fitW(){return Math.min(1,(bx.clientWidth-8)/li.naturalWidth);}
function setZ(z,cx,cy){const ox=(bx.scrollLeft+(cx??bx.clientWidth/2))/li.width,oy=(bx.scrollTop+(cy??bx.clientHeight/2))/li.height;Z=Math.max(.05,Math.min(z,8));li.style.width=(li.naturalWidth*Z)+'px';bx.scrollLeft=ox*li.width-(cx??bx.clientWidth/2);bx.scrollTop=oy*li.height-(cy??bx.clientHeight/2);document.getElementById('lbz').textContent=Math.round(Z*100)+'%%';}
function openLb(img){li.onload=()=>{setZ(fitW());bx.scrollTop=0;};li.src=img.src;document.getElementById('lbcap').textContent=img.alt||'';lb.classList.add('on');if(li.complete&&li.naturalWidth)li.onload();}
function closeLb(){lb.classList.remove('on');li.removeAttribute('src');}
document.querySelectorAll('.imgs img').forEach(i=>i.addEventListener('click',e=>{e.preventDefault();openLb(i);}));
li.addEventListener('click',e=>{const f=fitW(),r=bx.getBoundingClientRect();setZ(Math.abs(Z-f)<1e-3?Math.max(1,f*2):f,e.clientX-r.left,e.clientY-r.top);});
bx.addEventListener('wheel',e=>{if(!e.ctrlKey)return;e.preventDefault();setZ(Z*(e.deltaY<0?1.15:1/1.15),e.clientX-bx.getBoundingClientRect().left,e.clientY-bx.getBoundingClientRect().top);},{passive:false});
document.addEventListener('keydown',e=>{if(!lb.classList.contains('on'))return;if(e.key==='Escape')closeLb();if(e.key==='+'||e.key==='=')setZ(Z*1.25);if(e.key==='-')setZ(Z/1.25);});"""


def img_src(p, base, embed):
    if re.match(r"https?://", p):
        return p, True
    path = Path(p)
    if not path.is_absolute():
        path = (base / path).resolve()
    if not path.exists():
        return str(path), False
    if embed:
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}", True
    return path.as_uri(), True


def build(items, title, t, embed):
    e = html.escape
    groups = []
    for it in items:
        g = it.get("group") or t["other"]
        if g not in groups:
            groups.append(g)
    h = ['<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         f'<title>{e(title)}</title><style>{CSS}</style></head><body>',
         f'<h1>{e(t["head"])} — {e(title)}</h1><p class="note">{t["note"]}</p>',
         f'<div id="bar"><b id="cnt"></b><button onclick="recAll()">{e(t["rec_all"])}</button></div>']
    missing, n = [], 0
    for g in groups:
        h.append(f"<h2>{e(g)}</h2>")
        for it in [i for i in items if (i.get("group") or t["other"]) == g]:
            n += 1
            base = it["_base"]
            h.append(f'<div class="q" data-n="{n}" data-t="{e(it["title"])}"><h3>{n}. {e(it["title"])}</h3>'
                     f'<div class="d">{e(it.get("desc", ""))}</div><div class="imgs">')
            for p, cap in it.get("images", []):
                src, ok = img_src(p, base, embed)
                if ok:
                    h.append(f'<figure><a href="{e(src)}" target="_blank"><img src="{e(src)}" alt="{e(cap)}"></a><figcaption>{e(cap)}</figcaption></figure>')
                else:
                    missing.append(src)
                    h.append(f'<figure class="miss">{e(t["missing"])}: {e(src)}<figcaption>{e(cap)}</figcaption></figure>')
            h.append('</div><div class="opt">')
            for o in it["options"]:
                rec = o.strip().lower().startswith(REC_MARKS)
                h.append(f'<label{" class=rec" if rec else ""}><input type="radio" name="q{n}" value="{e(o)}"{" data-rec" if rec else ""}> {e(o)}</label>')
            h.append(f'</div><textarea placeholder="{e(t["note_ph"])}"></textarea>')
            if it.get("sheet"):
                src, ok = img_src(it["sheet"], base, embed)
                h.append(f'<div class="sheet">{e(t["sheet"])}: <a href="{e(src)}" target="_blank">{e(it["sheet"])}</a></div>')
            h.append("</div>")
    tj = json.dumps({k: t[k] for k in ("done", "none", "memo", "copied", "copy_fail")}, ensure_ascii=False)
    h.append(f'<h2>{e(t["collect_h"])}</h2><button onclick="collect()">{e(t["collect"])}</button> '
             f'<button onclick="copyOut()">{e(t["copy"])}</button> <span id="msg"></span>'
             f'<textarea id="out"></textarea>'
             f'<div id="lb"><div id="lbbar"><span id="lbcap"></span><b id="lbz"></b>'
             f'<button onclick="setZ(Z/1.25)">−</button><button onclick="setZ(Z*1.25)">+</button>'
             f'<button onclick="setZ(fitW())">{e(t["fit"])}</button><button onclick="setZ(1)">100%</button>'
             f'<button onclick="closeLb()">{e(t["close"])}</button></div><div id="lbbox"><img id="lbimg" alt=""></div></div>'
             f'<script>{JS % tj}</script></body></html>')
    return "\n".join(h), missing


def find_latest(cwd):
    for d in SEARCH_DIRS:
        found = sorted(f for pat in PATTERNS for f in (cwd / d).glob(pat))
        if found:
            last = max(f.stem.rsplit("_", 1)[-1] for f in found)
            return [f for f in found if f.stem.endswith("_" + last)]
    return []


def default_lang():
    loc = (locale.getlocale()[0] or "").lower()
    return "ko" if loc.startswith(("ko", "korean")) else "en"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Collect pending decisions (JSON) into one HTML page.")
    ap.add_argument("json", nargs="*", help="decision files; empty = newest decision_*.json / 결정_*.json in ./decisions, ./design or .")
    ap.add_argument("--out", help="output HTML path")
    ap.add_argument("--title")
    ap.add_argument("--lang", choices=("en", "ko"), default=None)
    ap.add_argument("--embed", action="store_true", help="put images inside the HTML (one file you can send or open on another device)")
    ap.add_argument("--check", action="store_true", help="validate only, write nothing")
    ap.add_argument("--no-open", action="store_true", help="do not open a browser")
    a = ap.parse_args(argv)
    cwd = Path.cwd()
    files = [Path(j) for j in a.json] or find_latest(cwd)
    if not files:
        print(f"No decision_*.json or 결정_*.json in {', '.join(str(cwd / d) for d in SEARCH_DIRS)}")
        return 1
    if a.lang:
        lang = a.lang
    elif any(f.name.startswith("결정_") for f in files):
        lang = "ko"
    elif all(f.name.startswith("decision_") for f in files):
        lang = "en"
    else:
        lang = default_lang()
    t = TEXT[lang]
    items, title, errors = [], None, []
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as ex:
            errors.append(f"{f}: {ex}")
            continue
        title = title or d.get("title")
        for it in d.get("items", []):
            it["_base"] = f.resolve().parent
            if not it.get("title"):
                errors.append(f"{f}: an item has no title")
            elif not 2 <= len(it.get("options", [])) <= 4:
                errors.append(f"{f}: '{it['title']}' needs 2-4 options")
            items.append(it)
    if errors:
        print("\n".join(errors))
        return 1
    title = a.title or title or t["head"]
    page, missing = build(items, title, t, a.embed)
    print("Files: " + ", ".join(str(f) for f in files))
    if missing:
        print(f"Missing images ({len(missing)}): " + ", ".join(missing))
    if a.check:
        print(f"OK: {len(items)} items" if not missing else "Check failed")
        return 1 if missing else 0
    if a.out:
        out = Path(a.out)
    else:
        outdir = cwd / "preview" if (cwd / "preview").is_dir() else files[0].resolve().parent
        out = outdir / f"decisions_{files[0].stem}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"Page: {out.resolve()}  ({len(items)} items)")
    if not a.no_open:
        webbrowser.open(out.resolve().as_uri())
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
