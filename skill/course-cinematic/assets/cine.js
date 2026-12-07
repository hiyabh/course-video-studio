// Level-2 helpers called from the chapter timelines. Deterministic: DOM is prepared once at build,
// every motion is a tween on the paused timeline.
window.CINE = {
  // Kinetic typography: each word slams in from big + blurred, in reading order.
  slam(tl, root, sel, t) {
    const el = root.querySelector(sel);
    if (!el) return;
    const words = [];
    const walk = (node) => {
      [...node.childNodes].forEach((ch) => {
        if (ch.nodeType === 3) {
          const frag = document.createDocumentFragment();
          ch.textContent.split(/(\s+)/).forEach((p) => {
            if (!p) return;
            if (/^\s+$/.test(p)) { frag.appendChild(document.createTextNode(p)); return; }
            const s = document.createElement("span");
            s.className = "kw2";
            s.textContent = p;
            frag.appendChild(s);
            words.push(s);
          });
          node.replaceChild(frag, ch);
        } else if (ch.nodeType === 1) {
          walk(ch);
        }
      });
    };
    walk(el);
    tl.fromTo(words, { opacity: 0, scale: 2.1, y: -34, filter: "blur(12px)" },
      { opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: 0.55, ease: "expo.out", stagger: 0.09 }, t);
  },

  // Illustration depth: rack focus in, light rays through the window, dust, slow 3D tilt.
  depth(tl, root, beatSel, kbSel, t0, dur, rays) {
    const kb = root.querySelector(kbSel);
    const illus = kb && kb.parentElement;
    if (!illus) return;
    const r = document.createElement("div");
    r.className = "cine-rays";
    r.style.setProperty("--rx", rays.x + "%");
    r.style.setProperty("--ry", rays.y + "%");
    illus.insertBefore(r, kb.nextSibling);
    const img = kb.querySelector("img");
    tl.fromTo(img, { filter: "blur(9px) brightness(0.8)" }, { filter: "blur(0px) brightness(1)", duration: 1.4, ease: "power2.out" }, t0);
    tl.fromTo(kb, { rotationY: rays.tilt, rotationX: 2.5, transformPerspective: 1700 },
      { rotationY: -rays.tilt * 0.4, rotationX: 0, duration: dur, ease: "sine.inOut" }, t0);
    tl.fromTo(r, { opacity: 0, rotation: -4 }, { opacity: 0.85, rotation: 3, duration: dur, ease: "sine.inOut" }, t0 + 0.3);
  },
};
