"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const press = (buttons, active) => buttons.forEach(b => b.setAttribute("aria-pressed", String(b === active)));

/* ---- Extra fonts. The page loads upright letters for sizes from 14 up; the rest arrives when a visitor asks for it.
   A font joins the page only once it is here, so text never drops to a system font. A failed download can be tried again. ---- */
const extra = {};
const loadFont = (file, family, style = "normal") => extra[file] ??=
  new FontFace(family, `url(assets/${file}.woff2)`, { style, weight: "100 1000", stretch: "25% 151%" }).load()
    .then(face => { document.fonts.add(face); }, error => { extra[file] = null; throw error; });

/* ---- Axes. Every control with the same data-axis stays in step. ---- */
const values = { ROND: 100, wght: 700, wdth: 100, opsz: 36, slnt: 0, size: innerWidth < 700 ? 56 : 96, listwdth: 100 };
const controls = $$("[data-axis]");
const fine = $$("#fine [data-axis]").map(input => input.dataset.axis);
for (const axis of fine) values[axis] = FONT.axes[axis][1];
const tuned = () => fine.filter(axis => values[axis] !== FONT.axes[axis][1]);

for (const input of controls) {
  const range = FONT.axes[input.dataset.axis.replace("list", "")];
  if (range) [input.min, , input.max] = range;
}

/* A browser needs about 5 ms to set text at an axis value it has not used before, and the page has some
   40 text styles. So each frame redraws what fits into its budget: text on screen first, in turn, and
   the rest once the slider rests. */
const BUDGET = 8;
const texts = $$(".bar-name, .hero h1 span, h2, h3, .cut, #sample, .weight-list li, .yi-big, .spec, blockquote, .big")
  .map(el => ({ el, els: [el], rows: el.matches(".weight-list li"), rond: 100, width: 100, seen: !!el.closest(".bar, .hero") }));
/* The character grid is redrawn in groups of cells. */
const grid = $("#grid"), gridArea = { el: grid, seen: false };
const cells = [];
/* Panels and controls are quick to draw. Those on screen change at once. */
const areas = $$(".bar, main > section, .license").map(el => ({ el, rond: 100, seen: el.matches(".bar, .hero") }));
let turn = 0, rested = true, frame = 0, restTimer;
const stale = t => t.rond !== values.ROND || (t.rows && t.width !== values.listwdth);
function redraw() {
  frame = 0;
  const end = performance.now() + BUDGET;
  for (const a of areas) if ((a.seen || rested) && a.rond !== values.ROND) a.el.style.setProperty("--r", (a.rond = values.ROND) / 100);
  const all = [...texts, ...cells];
  const due = t => ((t.area ?? t).seen || rested) && stale(t);
  for (let n = 0; n < all.length; n++, turn++) {
    const t = all[turn %= all.length];
    if (!due(t)) continue;
    if (performance.now() > end) break;
    t.rond = values.ROND;
    for (const el of t.els) el.style.setProperty("--rond", t.rond);
    if (t.rows) t.el.style.setProperty("--listwdth", t.width = values.listwdth);
    t.els[0].getBoundingClientRect();   // lay it out now, so the clock counts it
  }
  if (all.some(due)) redrawSoon();
}
function redrawSoon() { frame ||= requestAnimationFrame(redraw); }
const byElement = new Map([...texts, ...areas, gridArea].map(item => [item.el, item]));
const watch = new IntersectionObserver(entries => {
  for (const { target, isIntersecting } of entries) byElement.get(target).seen = isIntersecting;
  redrawSoon();
});
for (const el of byElement.keys()) watch.observe(el);

function set(axis, value) {
  values[axis] = Number(value);
  if (axis === "ROND" || axis === "listwdth") {
    rested = false;
    clearTimeout(restTimer);
    restTimer = setTimeout(() => { rested = true; redrawSoon(); }, 200);
    redrawSoon();
  } else if (fine.includes(axis)) {
    $("#sample").style.setProperty("--fine", tuned().map(a => `, "${a}" ${values[a]}`).join(""));
  } else $("#sample").style.setProperty("--" + axis, value);
  if (axis === "ROND") press($$("[data-rond]"), $(`[data-rond="${value}"]`));
  for (const el of controls) if (el.dataset.axis === axis && el.value !== String(value)) el.value = value;
  for (const el of $$(`[data-out="${axis}"]`)) el.textContent = Math.round(value);
  $("#css-out").textContent = css();
  showWait();
}

/* Slanted letters and optical sizes under 14 need the "full" font, the fine-tuning axes the "all" font.
   "all" can do everything "full" can. */
const state = { full: "", all: "" };
const busy = name => state[name] === "ready" || state[name] === "loading";
function showWait() {
  if (state.all === "ready") return;
  const wait = { slnt: values.slnt < 0, opsz: values.opsz < 14 };
  for (const axis in wait) if (wait[axis] && state.full !== "ready") $(`[data-out="${axis}"]`).textContent = state.full || state.all;
  for (const axis of tuned()) $(`[data-out="${axis}"]`).textContent = state.all;
}
function need(name) {
  if (busy(name) || busy("all")) return;
  state[name] = "loading";
  loadFont("webfont-" + name, name === "all" ? "Page Font All" : "Page Font Full").then(
    () => { state[name] = "ready"; $("#sample").classList.add(name); },
    () => { state[name] = "not loaded"; },
  ).then(() => {
    for (const axis of ["slnt", "opsz", ...fine]) $(`[data-out="${axis}"]`).textContent = Math.round(values[axis]);
    showWait();
  });
}
const css = (v = values) => `font-variation-settings: ` +
  ["wght", "wdth", "opsz", "slnt", "ROND", ...tuned()].map(a => `"${a}" ${Math.round(v[a])}`).join(", ") + ";";

for (const axis in values) set(axis, values[axis]);
/* At most one update a frame, with the newest value. */
const waiting = new Map();
function setSoon(axis, value) {
  if (!waiting.size) requestAnimationFrame(() => {
    const now = [...waiting];
    waiting.clear();
    for (const change of now) set(...change);
    if (now.some(([a]) => fine.includes(a))) cssOut.style.minHeight = heightAt(cssOut, 100) + "px";
  });
  waiting.set(axis, value);
}
document.addEventListener("input", e => {
  if (!e.target.dataset.axis) return;
  opening = false;
  const { axis } = e.target.dataset, value = Number(e.target.value);
  /* Optical size: start on the way down, so the font is here by 14. */
  if (axis === "slnt" || (axis === "opsz" && value < Math.min(values.opsz, 36))) need("full");
  if (fine.includes(axis)) need("all");
  setSoon(axis, value);
});
for (const b of $$("[data-rond]")) b.addEventListener("click", () => { opening = false; set("ROND", b.dataset.rond); });

$("#fine").addEventListener("toggle", e => { if (e.target.open) need("all"); });
$("#reset").addEventListener("click", () => { for (const axis of fine) setSoon(axis, FONT.axes[axis][1]); });

/* ---- Opening: the page starts sharp and rounds itself once. ---- */
let opening = !matchMedia("(prefers-reduced-motion: reduce)").matches && scrollY < 100 && !location.hash;
if (opening) set("ROND", 0);
const fontReady = document.fonts.load('1em "Page Font"').catch(() => {});
const opened = fontReady.then(() => new Promise(done => {
  const start = performance.now() + 500;
  requestAnimationFrame(function step(now) {
    if (!opening) return done();
    const t = Math.min(1, Math.max(0, (now - start) / 1400));
    set("ROND", Math.round(100 * (1 - (1 - t) ** 3)));
    if (t < 1) requestAnimationFrame(step); else done();
  });
}));

/* ---- Large text can rewrap as it rounds. Reserve its tallest height, so nothing below it moves.
   One measurement at a time, so the page keeps answering. Not before the font is here: heights measured
   in the system font would be wrong and stay. ---- */
const cssOut = $("#css-out");
const large = [...$$("h2, blockquote"), $("#sample"), cssOut];
const longest = { wght: 1000, wdth: 100, opsz: 100, slnt: -10, ROND: 100 };
function heightAt(el, rond) {
  const before = [el.style.getPropertyValue("--rond"), el.style.minHeight];
  el.style.setProperty("--rond", rond);
  el.style.minHeight = "";
  if (el === cssOut) el.textContent = css({ ...values, ...longest });
  const { height } = el.getBoundingClientRect();
  if (el === cssOut) el.textContent = css();
  el.style.setProperty("--rond", before[0]);
  el.style.minHeight = before[1];
  return height;
}
let heldWidth = 0, holdTimer;
async function hold() {
  if (heldWidth === innerWidth) return;
  const width = heldWidth = innerWidth;
  for (const el of large) {
    let tallest = 0;
    for (const rond of el === cssOut ? [100] : [0, 25, 50, 75, 100]) {
      tallest = Math.max(tallest, heightAt(el, rond));
      await new Promise(next => setTimeout(next));
      if (heldWidth !== width) return;
    }
    el.style.minHeight = tallest + "px";
  }
}
opened.then(hold).then(() => addEventListener("resize", () => {
  clearTimeout(holdTimer);
  holdTimer = setTimeout(hold, 150);
}));

/* ---- What rounding removes ---- */
const cuts = $$("[data-cut]");
/* Round letters stand closer together than sharp ones, so each is placed over its sharp letter. */
function showCut(word) {
  $(".cut-sharp").textContent = word;
  $(".cut-round").replaceChildren(...FONT.overlay[word].map(([x, move], i) => {
    const letter = document.createElement("b");
    letter.textContent = [...word][i];
    letter.style.left = `calc((${x} + ${move} * var(--rond) / 100) * 1em)`;
    return letter;
  }));
}
showCut(cuts[0].dataset.cut);
for (const b of cuts) b.addEventListener("click", () => {
  showCut(b.dataset.cut);
  press(cuts, b);
});

/* ---- Tester ---- */
const sample = $("#sample");
sample.contentEditable = "plaintext-only";
if (sample.contentEditable !== "plaintext-only") sample.contentEditable = "true";
const pick = $("#pick");
pick.addEventListener("change", () => {
  sample.textContent = pick.value;
  sample.lang = pick.selectedOptions[0].dataset.lang;
});
/* After typing no sample is chosen, so any of them can be picked again. */
sample.addEventListener("input", () => { pick.value = ""; });
$("#copy").addEventListener("click", async e => {
  let done = "Copied";
  try { await navigator.clipboard.writeText(css()); } catch { done = "Select the text to copy"; }
  $("#status").textContent = e.target.textContent = done;
  setTimeout(() => { e.target.textContent = "Copy CSS"; }, 1800);
});

/* ---- Switches ---- */
$("#slanted").addEventListener("change", async ({ target }) => {
  if (target.checked) {
    target.setAttribute("aria-busy", "true");
    try { await loadFont("webfont-slanted", "Page Font", "oblique 10deg"); }
    catch { target.checked = false; $("#status").textContent = "The slanted font did not load. Try again."; }
    target.removeAttribute("aria-busy");
  }
  $(".weight-list").classList.toggle("slanted", target.checked);
});
$("#four").addEventListener("change", e => { $("#yi-word").style.fontFeatureSettings = e.target.checked ? '"ss01"' : ""; });
$("#kern").addEventListener("change", e => { $("#kern-word").style.fontKerning = e.target.checked ? "" : "none"; });

/* ---- Characters ---- */
const inspect = button => {
  press($$("[aria-pressed=true]", grid), null);
  $$("[tabindex='0']", grid).forEach(b => { b.tabIndex = -1; });
  button.setAttribute("aria-pressed", "true");
  button.tabIndex = 0;
  $("#big").textContent = button.textContent;
  $("#char-name").textContent = button.title;
  $("#char-code").textContent = "U+" + button.value;
};
const showGroup = group => {
  grid.replaceChildren(...group.chars.map(([cp, name]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.tabIndex = -1;
    b.title = name;
    b.setAttribute("aria-label", name);
    b.setAttribute("aria-pressed", "false");
    b.style.setProperty("--rond", values.ROND);
    b.value = cp.toString(16).toUpperCase().padStart(4, "0");
    b.textContent = (group.name === "Combining marks" ? "o" : "") + String.fromCodePoint(cp);
    return b;
  }));
  cells.length = 0;
  for (let i = 0; i < grid.children.length; i += 24)
    cells.push({ els: [...grid.children].slice(i, i + 24), area: gridArea, rond: values.ROND });
  inspect(grid.firstChild);
};
FONT.groups.forEach((group, i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = `${group.name} ${group.chars.length}`;
  b.addEventListener("click", () => { showGroup(group); press($$("button", $("#groups")), b); });
  $("#groups").append(b);
  b.setAttribute("aria-pressed", String(i === 0));
});
showGroup(FONT.groups[0]);
grid.addEventListener("click", e => { if (e.target.matches("button")) inspect(e.target); });
grid.addEventListener("keydown", e => {
  const all = [...grid.children], at = all.indexOf(e.target);
  const columns = getComputedStyle(grid).gridTemplateColumns.split(" ").length;
  const to = { ArrowRight: at + 1, ArrowLeft: at - 1, ArrowDown: at + columns, ArrowUp: at - columns, Home: 0, End: all.length - 1 }[e.key];
  if (at < 0 || to === undefined) return;
  e.preventDefault();
  if (all[to]) { inspect(all[to]); all[to].focus(); }
});

/* ---- Mark the current section in the top bar ---- */
const links = new Map($$(".bar nav a").map(a => [a.hash.slice(1), a]));
const seen = new IntersectionObserver(entries => {
  for (const e of entries) links.get(e.target.id)?.toggleAttribute("aria-current", e.isIntersecting);
}, { rootMargin: "-30% 0px -69% 0px" });
for (const id of links.keys()) seen.observe(document.getElementById(id));
