# -*- coding: utf-8 -*-
"""Brand beat: the קוד לחיים logo builds itself (a </> mark shrinks onto the tree's own mark while the tree
grows around it, then the name lands). Recreates the intro-video animation (codelachaim-intro-video, s2-brand)
on the course's dark ground. The image is common/brand/tree-dark.png, copied to assets/img/ by build_video."""
from beat_util import esc

TREE_IMG = "brand-tree"
TREE_W, TREE_H = 520, 536          # tree-dark.png is 1175x1212
TREE_TOP = 110
MARK_AT = (51.7, 35.6)             # where the logo's own </> sits inside the tree, in % of the tree box
MARK_W, MARK_H = 300, 202
MARK_SCALE = 0.45
WORD_TOP = TREE_TOP + TREE_H + 40
STAGE_W = 1920

MARK_SVG = ('<svg class="bmark" viewBox="0 0 215 145"><g fill="none" stroke="#ffffff" stroke-width="20" '
            'stroke-linecap="round" stroke-linejoin="round"><polyline points="62,25 16,72 62,120"/>'
            '<line x1="126" y1="12" x2="90" y2="134"/><polyline points="153,25 199,72 153,120"/></g></svg>')


def _geometry():
    tree_left = (STAGE_W - TREE_W) / 2
    mark_x = tree_left + TREE_W * MARK_AT[0] / 100
    mark_y = TREE_TOP + TREE_H * MARK_AT[1] / 100
    start_x, start_y = STAGE_W / 2, TREE_TOP + TREE_H * 0.62   # the mark starts big, low in the centre
    return tree_left, (round(mark_x - start_x, 1), round(mark_y - start_y, 1)), (start_x, start_y)


def logo_html(bid, sub=""):
    tree_left, _, (sx, sy) = _geometry()
    sub_html = f'<div class="bsub" style="top:{WORD_TOP + 150}px">{esc(sub)}</div>' if sub else ""
    return (f'<div class="brand" id="{bid}-brand">'
            f'<div class="bglow" style="left:{tree_left - 140}px;top:{TREE_TOP - 120}px;width:{TREE_W + 280}px;height:{TREE_W + 280}px"></div>'
            f'<img class="btree" src="assets/img/{TREE_IMG}.png" alt="קוד לחיים" '
            f'style="left:{tree_left}px;top:{TREE_TOP}px;width:{TREE_W}px;height:{TREE_H}px" />'
            f'<div class="bmark-box" style="left:{sx - MARK_W / 2}px;top:{sy - MARK_H / 2}px;width:{MARK_W}px;height:{MARK_H}px">{MARK_SVG}</div>'
            f'<div class="bword" style="top:{WORD_TOP}px"><span class="w1">קוד</span><span class="w2">לחיים</span></div>'
            f'{sub_html}</div>')


def logo_js(bid, s, sub=""):
    _, (dx, dy), _ = _geometry()
    root = f'R.querySelector("#{bid}-brand'
    at = MARK_AT
    sub_js = ([f'tl.fromTo({root} .bsub"), {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, '
               f'{round(s + 1.8, 2)});'] if sub else [])
    return sub_js + [
        f'tl.fromTo({root} .bmark-box"), {{ x: 0, y: 0, scale: 1, opacity: 1 }}, '
        f'{{ x: {dx}, y: {dy}, scale: {MARK_SCALE}, duration: 0.6, ease: "power3.inOut" }}, {round(s + 0.2, 2)});',
        f'tl.fromTo({root} .btree"), {{ clipPath: "circle(0% at {at[0]}% {at[1]}%)", scale: 0.9, transformOrigin: "{at[0]}% {at[1]}%" }}, '
        f'{{ clipPath: "circle(80% at {at[0]}% {at[1]}%)", scale: 1, duration: 0.9, ease: "power3.out" }}, {round(s + 0.7, 2)});',
        f'tl.to({root} .bmark-box"), {{ opacity: 0, duration: 0.25 }}, {round(s + 1.0, 2)});',
        f'tl.fromTo({root} .bglow"), {{ opacity: 0, scale: 0.5 }}, {{ opacity: 1, scale: 1, duration: 0.7, ease: "power2.out" }}, {round(s + 0.7, 2)});',
        f'tl.fromTo({root} .w1"), {{ opacity: 0, y: 50, scale: 1.25 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.35, ease: "power4.out" }}, {round(s + 1.1, 2)});',
        f'tl.fromTo({root} .w2"), {{ opacity: 0, y: 50, scale: 1.25 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.35, ease: "power4.out" }}, {round(s + 1.35, 2)});',
        f'tl.fromTo({root} .btree"), {{ y: 0 }}, {{ y: -8, duration: 2.4, ease: "sine.inOut", immediateRender: false }}, {round(s + 1.7, 2)});',
    ]


def brand(bid, b, s, dur, rel, i):
    sub = b.get("sub", "")
    return f'<div class="in">{logo_html(bid, sub)}</div>', logo_js(bid, s, sub)


def closing_logo(bid, b, s, dur, rel, i):
    """END(..., logo=True): the course ends on the logo, with the END title as the line under it."""
    sub = " · ".join(x for x in (b.get("title"), b.get("sub")) if x)
    return f'<div class="in closing">{logo_html(bid, sub)}</div>', logo_js(bid, s, sub)


RENDER = {"brand": brand}
