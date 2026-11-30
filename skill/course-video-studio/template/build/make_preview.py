# -*- coding: utf-8 -*-
"""Local preview page of the whole course: 'צפייה בקורס.html' in the course root (videos play from disk).

A sticky bar sets one playback speed for every lesson (buttons, or the D / S / R keys), switches between the
regular and the cinematic edition when both exist, moves on to the next lesson and marks watched lessons.

    python -X utf8 make_preview.py
"""
import html
import json
from urllib.parse import quote

from course import COURSE, MODULES, OUT, PARTS, ROOT, lesson_meta
from make_docs import fmt, minutes
from render_video import out_paths

PAGE = ROOT / "צפייה בקורס.html"
CINEMATIC_DIR = ROOT / "סרטונים קולנועיים"   # written by the course-cinematic skill, same tree as OUT
EDITIONS = (("cin", "קולנועית", CINEMATIC_DIR), ("std", "רגילה", OUT))
SPEEDS = (1, 1.25, 1.5, 1.75, 2, 2.5, 3)
RATE_LIMITS = {"minRate": 0.25, "maxRate": 4, "step": 0.25}   # reachable with the S / D keys
CSS = """
:root{--bg:#11131B;--card:#1C1F2B;--fg:#F5F0E8;--muted:#A7ACBD;--acc:#EE9A70;--line:#33384A}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:Assistant,Rubik,Arial,sans-serif}
header{padding:48px 16px 24px;text-align:center}h1{margin:0;font:700 clamp(36px,6vw,64px)/1.1 Rubik,Arial;color:var(--acc)}
header p{color:var(--muted);font-size:20px;margin:12px 0 0}
main{max-width:1200px;margin:0 auto;padding:0 16px 64px}
h2{font:700 28px Rubik,Arial;margin:40px 0 16px;border-inline-start:6px solid var(--acc);padding-inline-start:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:20px}
.card{background:var(--card);border-radius:16px;overflow:hidden;position:relative}
video{width:100%;display:block;background:#000;aspect-ratio:16/9}
.meta{padding:14px 18px}.meta b{font-size:20px}.meta div{color:var(--muted);margin-top:4px}
.dur{float:left;color:var(--acc);font-weight:700}.missing{padding:40px;text-align:center;color:var(--muted)}
h1.part{font-size:clamp(28px,4vw,40px);margin:64px 0 4px;color:var(--fg)}.goal{color:var(--muted);margin:0 0 8px;font-size:18px}
#bar{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:10px 24px;align-items:center;justify-content:center;
padding:10px 16px;background:rgba(17,19,27,.94);backdrop-filter:blur(8px);border-block-end:1px solid var(--line);font-size:16px}
.grp{display:flex;align-items:center;gap:6px;flex-wrap:wrap}.lbl{color:var(--muted);margin-inline-end:4px}
#bar button{font:600 15px Rubik,Arial;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:7px 12px;min-width:44px;cursor:pointer}
#bar button:hover{border-color:var(--acc)}
#bar button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--bg)}
#bar button:focus-visible,#bar input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
#rate-now{color:var(--acc);font-weight:700;min-width:48px;text-align:center}
#bar label{cursor:pointer}#bar input{accent-color:var(--acc);width:18px;height:18px;margin:0}
.hint{color:var(--muted);font-size:14px}
.card.watched::after{content:"נצפה";position:absolute;top:10px;inset-inline-start:10px;background:var(--acc);color:var(--bg);
font:700 14px Rubik,Arial;padding:4px 10px;border-radius:999px;pointer-events:none}
.card.fallback .meta::after{content:"אין גרסה קולנועית, מוצגת הרגילה";display:block;color:var(--muted);font-size:14px;margin-top:6px}
@media (max-width:600px){.hint{display:none}#bar{gap:8px 14px;font-size:15px}#bar button{padding:6px 9px;min-width:38px}}
"""
JS = """
(function () {
  var CFG = __CFG__;
  var RATE_KEY = 'coursePreview.rate', EDITION_KEY = 'coursePreview.edition', AUTO_KEY = 'coursePreview.autoNext';
  var WATCHED_KEY = 'coursePreview.watched.' + CFG.course;
  var videos = Array.prototype.slice.call(document.querySelectorAll('video[data-lid]'));
  var bar = document.getElementById('bar');
  var autoNext = document.getElementById('auto-next');
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* page works without it */ } }
  };
  var rate = 1, edition = 'std', watched = store.get(WATCHED_KEY, {});

  function clamp(r) { return Math.min(CFG.maxRate, Math.max(CFG.minRate, Math.round(r * 100) / 100)); }

  function press(attr, value) {
    bar.querySelectorAll('[data-' + attr + ']').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-' + attr) === String(value)));
    });
  }

  // preload="none": the browser resets playbackRate to defaultPlaybackRate when a file loads, so set both.
  function setRate(r) {
    rate = clamp(Number(r) || 1);
    store.set(RATE_KEY, rate);
    videos.forEach(function (v) { v.defaultPlaybackRate = rate; v.playbackRate = rate; });
    press('rate', rate);
    document.getElementById('rate-now').textContent = '\\u00d7' + rate;
  }

  function editionFor(v) {
    if (edition === 'cin' && v.dataset.cin) return 'cin';
    return v.dataset.std ? 'std' : 'cin';
  }

  function markCard(v) {
    var card = v.closest('.card');
    card.classList.toggle('watched', !!watched[v.dataset.lid + '|' + v.dataset.shown]);
    card.classList.toggle('fallback', edition === 'cin' && !v.dataset.cin);
  }

  function refreshWatched() {
    videos.forEach(markCard);
    var seen = videos.filter(function (v) { return watched[v.dataset.lid + '|' + v.dataset.shown]; }).length;
    document.getElementById('watched-count').textContent = 'נצפו ' + seen + ' מתוך ' + videos.length;
  }

  // A lesson that is playing keeps its position, so the two editions can be compared at the same moment.
  function swapSource(v) {
    var next = editionFor(v), at = v.currentTime, playing = !v.paused && !v.ended;
    if (v.dataset.shown === next) return;
    v.dataset.shown = next;
    v.poster = v.dataset[next + 'Poster'];
    v.src = v.dataset[next];
    v.defaultPlaybackRate = rate;
    if (!playing) return;
    v.addEventListener('loadedmetadata', function () { v.currentTime = at; }, { once: true });
    play(v);
  }

  function setEdition(e) {
    edition = e === 'cin' && CFG.hasCinematic ? 'cin' : 'std';
    store.set(EDITION_KEY, edition);
    videos.forEach(swapSource);
    press('edition', edition);
    refreshWatched();
  }

  function play(v) { var p = v.play(); if (p) p.catch(function () { /* blocked autoplay: the user presses play */ }); }

  function onEnded(v) {
    watched[v.dataset.lid + '|' + v.dataset.shown] = 1;
    store.set(WATCHED_KEY, watched);
    refreshWatched();
    var next = videos[videos.indexOf(v) + 1];
    if (!next || !autoNext.checked) return;
    next.closest('.card').scrollIntoView({ behavior: 'smooth', block: 'center' });
    play(next);
  }

  function onKey(e) {
    var steps = { KeyD: CFG.step, KeyS: -CFG.step };
    if (e.ctrlKey || e.altKey || e.metaKey || e.target.matches('input:not([type=checkbox]),textarea,select')) return;
    if (e.code === 'KeyR') setRate(1);
    else if (steps[e.code]) setRate(rate + steps[e.code]);
    else return;
    e.preventDefault();
  }

  function onBarClick(e) {
    var b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.rate) setRate(b.dataset.rate);
    else if (b.dataset.edition) setEdition(b.dataset.edition);
    else if (b.id === 'watched-reset') { watched = {}; store.set(WATCHED_KEY, watched); refreshWatched(); }
  }

  videos.forEach(function (v) {
    v.addEventListener('play', function () { videos.forEach(function (o) { if (o !== v) o.pause(); }); });
    v.addEventListener('ended', function () { onEnded(v); });
    // speed picked in the player's own menu: the bar follows it
    v.addEventListener('ratechange', function () { if (v.playbackRate !== rate) setRate(v.playbackRate); });
  });
  bar.addEventListener('click', onBarClick);
  document.addEventListener('keydown', onKey);
  autoNext.checked = store.get(AUTO_KEY, true) !== false;
  autoNext.addEventListener('change', function () { store.set(AUTO_KEY, autoNext.checked); });
  setRate(store.get(RATE_KEY, 1));
  setEdition(store.get(EDITION_KEY, 'cin'));
})();
"""


def rel(p):
    return quote(p.relative_to(ROOT).as_posix())


def sources(lid):
    """The (mp4, poster) on disk for each edition of the lesson, keyed 'cin' / 'std'.

    An edition delivered without its own thumbnail borrows the regular one.
    """
    regular = out_paths(lid)
    found = {}
    for key, _, base in EDITIONS:
        mp4, jpg = (base / p.relative_to(OUT) for p in regular)
        if mp4.exists():
            found[key] = (mp4, jpg if jpg.exists() else regular[1])
    return found


def video_tag(lid, found):
    shown = next(iter(found))   # EDITIONS order: the page opens on the cinematic file, with no source swap on load
    data = "".join(f' data-{key}="{rel(mp4)}" data-{key}-poster="{rel(jpg)}"' for key, (mp4, jpg) in found.items())
    mp4, jpg = found[shown]
    return (f'<video controls preload="none" data-lid="{lid}" data-shown="{shown}"{data} poster="{rel(jpg)}" '
            f'src="{rel(mp4)}"></video>')


def card(lid):
    meta = lesson_meta(lid)
    found = sources(lid)
    media = video_tag(lid, found) if found else '<div class="missing">הסרטון עדיין לא נוצר</div>'
    return (f'<div class="card">{media}<div class="meta"><span class="dur">{fmt(minutes(lid))}</span>'
            f'<b>{meta["num"]} {html.escape(meta["title"])}</b><div>{html.escape(meta["promise"])}</div></div></div>')


def both_editions():
    """The edition switch only makes sense when lessons exist in both folders (a cinematic-only course has one)."""
    lids = [lid for m in MODULES for lid, _, _ in m["lessons"]]
    return {key for lid in lids for key in sources(lid)} == {key for key, _, _ in EDITIONS}


def bar_html():
    speeds = "".join(f'<button type="button" data-rate="{s}" aria-pressed="false" dir="ltr">{s}</button>' for s in SPEEDS)
    editions = ""
    if both_editions():
        editions = '<div class="grp"><span class="lbl">מהדורה</span>' + "".join(
            f'<button type="button" data-edition="{key}" aria-pressed="false">{name}</button>'
            for key, name, _ in EDITIONS) + "</div>"
    return ('<div id="bar" role="toolbar" aria-label="בקרת צפייה">'
            f'<div class="grp"><span class="lbl">מהירות</span>{speeds}<output id="rate-now" dir="ltr"></output></div>'
            f'{editions}<label class="grp"><input type="checkbox" id="auto-next" checked>ממשיך לשיעור הבא</label>'
            '<div class="grp"><span id="watched-count"></span><button type="button" id="watched-reset">איפוס</button></div>'
            '<div class="grp hint">מקלדת: D מהר יותר, S לאט יותר, R מהירות רגילה</div></div>')


def sections_html():
    sections = ""
    for key, part in PARTS.items():
        head = "בונוס" if key == "בונוס" else f'רמת {part["name"]}: {part["tag"]}'
        sections += f'<h1 class="part">{html.escape(head)}</h1><p class="goal">{html.escape(part["goal"])}</p>'
        sections += "".join(
            f'<h2>פרק {m["n"]}: {html.escape(m["name"])}</h2><div class="grid">'
            + "".join(card(lid) for lid, _, _ in m["lessons"]) + "</div>" for m in MODULES if m["part"] == key)
    return sections


def page_html():
    title = html.escape(COURSE["title"])
    cfg = {"course": COURSE["title"], "hasCinematic": CINEMATIC_DIR.is_dir(), **RATE_LIMITS}
    script = JS.replace("__CFG__", json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/"))
    return (f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body>'
            f'<header><h1>{title}</h1><p>{html.escape(COURSE["subtitle"])}</p></header>{bar_html()}'
            f'<main>{sections_html()}</main><script>{script}</script></body></html>')


def main():
    PAGE.write_text(page_html(), encoding="utf-8")
    print("preview:", PAGE)


if __name__ == "__main__":
    main()
