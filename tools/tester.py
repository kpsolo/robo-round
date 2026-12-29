"""Write a test page for a built font: a slider for every axis, test texts, and views that show where a style breaks.

    python tools/tester.py [FONT.ttf] [--versions build/versions] [--out build/tester.html]

Open the page in a browser (double-click it). It reads the font next to it, so it works without a server.
A preview pane that cannot read files next to the page shows a red note; --embed puts the font inside the page.
build.py writes it after every build. Views:
- Text: one sample at the chosen style. Click the text to type your own.
- Sizes: the sample from 10 to 144 px. With "optical size follows size" each line uses its own optical size.
- Along an axis: the sample at 9 steps of one axis. A bad master shows as one line that breaks the row.
- Weights and widths: a grid of 4 weights by 3 widths at the other settings.
- Letter by letter: every letter between n n and o o (H H and O O for capitals), to judge spacing.
The address of the page keeps the settings, so a style that shows a problem can be bookmarked or sent.
Two comparisons help to spot a problem. "Compare with" shows an older version in red, under the new
one or as a line above it: an earlier build (build.py keeps the last ten in build/versions), the font
before the Latin kerning repair, or the original Roboto Flex. The other one puts the same text without
kerning under the kerned text.
"""
import argparse, base64, glob, json, os
from fontTools.ttLib import TTFont

MAIN = ["ROND", "wght", "wdth", "opsz", "slnt", "GRAD"]     # the others are fine-tuning axes
NAMES = {"ROND": "Roundness", "wght": "Weight", "wdth": "Width", "opsz": "Optical size", "slnt": "Slant", "GRAD": "Grade",
         "XTRA": "Counter width", "XOPQ": "Thick stroke", "YOPQ": "Thin stroke", "YTLC": "Lowercase height", "YTUC": "Uppercase height",
         "YTAS": "Ascender height", "YTDE": "Descender depth", "YTFI": "Figure height"}
SAMPLES = {
    "Ukrainian: text": ("uk", "Її очі сяяли, коли поїзд під’їжджав до Києва. Жебракують філософи при ґанку церкви в Гадячі, ще й шатро їхнє п’яне знаємо. "
                              "Україна, Львів, Харків, Одеса, Тернопіль, Ужгород, Запоріжжя. Щастя, їжак, з’їзд, ґудзик, єдність, кав’ярня, пів’яблука, об’єднання."),
    "Ukrainian: headline": ("uk", "Їжак їсть її яблука\nКиїв Україна Європа\nТолока Гурт Удача\nЖАГА ТАК ГУК РУКА"),
    "Ukrainian: pairs": ("uk", "ГА ТА УА РА ГД ТЛ УД УЛ КА ЖК ХА АЧ АТ АУ ОА ОУ ЕЛ ДЛ ЦЛ ЕД ГО ТО УО РО То Та Те Ту Ти Тя Га Го Уд Уо Ка Ко Ру Ре "
                           "го га гд та то те ту ко ку ка ат ьт ят її ЇЇ її́ ’я ’є «Т Т» У» Г. Т. У. Р. г. т. у. Г, Т, У, ї! (ї) Її Кї Гї Уї"),
    "Ukrainian: stress marks": ("uk", "за́мок замо́к, му́ка мука́, а́тлас атла́с, доро́га дорога́, її́ їжа́к, по́літ полі́т, обі́д, ю́рба, я́блуко, є́дність"),
    "English: text": ("en", "The quick brown fox jumps over the lazy dog. Sphinx of black quartz, judge my vow. Type is the voice of the page: "
                            "rhythm, weight and white space carry the meaning before a single word is read. Wave, Tokyo, Avatar, Yacht, Fjord, Kayak."),
    "English: headline": ("en", "Robo Round\nHamburgefonstiv\nTyping Waves Today\nKAYAK AVATAR LTD"),
    "English: pairs": ("en", "AV AW AY AT TA VA WA YA LT LV LY FA PA KA KO KY KV XA RA To Te Ta Tr Ty Vo Va Ye Yo We Wa Ky Ka P. P, F. F, T. T, V. V, "
                             "W. Y. Y, r. r, y. y, v. w. f. L’ A’ ’s “A “T T” rf rt ff fi tt ry rv ox xo ke ko"),
    "Other languages": ("", "Polski: Zażółć gęślą jaźń. Deutsch: Falsches Üben von Xylophonmusik quält jeden größeren Zwerg. "
                            "Français: Portez ce vieux whisky au juge blond qui fume. Čeština: Příliš žluťoučký kůň úpěl ďábelské ódy. "
                            "Español: El pingüino Wenceslao hizo kilómetros bajo exhaustiva lluvia y frío. Türkçe: Pijamalı hasta yağız şoföre çabucak güvendi. "
                            "Tiếng Việt: Do bạch kim rất quý nên sẽ dùng để lắp vô xương. Ελληνικά: Ξεσκεπάζω την ψυχοφθόρα βδελυγμία. "
                            "Български: Жълтата дюля беше щастлива, че пухът, който цъфна, замръзна като гьон. Српски: Љубазни фењерџија чађавог лица хоће да ми покаже штос."),
    "Figures and signs": ("", "0123456789 1/2 3/4 $1,234.50 €99 ₴450 25% №7 +380 (44) 123-45-67 10:45 2026-12-27 #tag @name a/b a\\b [x] {y} «лапки» “quotes” ‘single’ "
                              "— – - … ! ? ; : * & § © ® ™ ° ′ ″ + − × ÷ = ≠ < > ≤ ≥ ~ ^ _ |"),
    "All letters": ("", "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz\nАБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ абвгґдеєжзиіїйклмнопрстуфхцчшщьюя\n"
                        "ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞ àáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿ ĄĆĘŁŃŚŹŻ ąćęłńśźż ČĎĚŇŘŠŤŮŽ čďěňřšťůž ĞİŞ ğış"),
}
PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>__TITLE__ tester</title>
<style>
@font-face{font-family:New;src:url("__FONT__")}
__OLDFACES__
:root{--bg:#f4f3ee;--ink:#17201c;--mute:#66706a;--line:#d5d6cc;--panel:#fbfaf6;--red:#e0392f;--accent:#1f5c48}
.dark{--bg:#141815;--ink:#ecefe9;--mute:#9aa49d;--line:#2e3631;--panel:#1b201c;--accent:#7fd0ae}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{display:grid;grid-template-columns:330px 1fr;background:var(--bg);color:var(--ink);font:13px/1.35 system-ui,Segoe UI,sans-serif}
aside{background:var(--panel);border-right:1px solid var(--line);overflow:auto;padding:14px 16px 30px}
main{overflow:auto;padding:26px 34px 60px}
h1{font-size:15px;margin:0 0 2px}small,.mute{color:var(--mute)}
h2{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin:18px 0 6px;font-weight:600}
label{display:block}select,button,input[type=number]{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:4px 8px}
select{width:100%}button{cursor:pointer}button:hover{border-color:var(--accent)}button.on{background:var(--accent);color:var(--panel);border-color:var(--accent)}
.row{display:grid;grid-template-columns:1fr 62px;gap:2px 8px;align-items:center;margin:0 0 7px}
.row span{grid-column:1/3;display:flex;justify-content:space-between}.row b{font-weight:500}.row i{font-style:normal;color:var(--mute);font-size:11px}
.row input[type=range]{width:100%;accent-color:var(--accent);margin:0}.row input[type=number]{width:62px;padding:2px 4px}
.row.changed b{color:var(--accent);font-weight:700}
.chips{display:flex;flex-wrap:wrap;gap:5px}.chips button{padding:3px 8px}
.check{display:flex;gap:7px;align-items:center;margin:4px 0}
details summary{cursor:pointer;color:var(--mute);margin:10px 0 8px}
.block{position:relative;margin:0 0 22px}.block .tag{font:11px/1.2 system-ui,sans-serif;color:var(--mute);margin:0 0 3px;font-variation-settings:normal}
.t{font-family:New,sans-serif;white-space:pre-wrap;overflow-wrap:anywhere;outline:none;position:relative}
.u{position:absolute;left:0;top:0;right:0;color:var(--red);pointer-events:none;user-select:none}.above{color:var(--red);margin-bottom:.12em}
.grid{display:grid;gap:18px 26px}.css{font:12px/1.4 ui-monospace,Consolas,monospace;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:7px;word-break:break-all;margin-top:6px;user-select:all}
@media(max-width:800px){body{grid-template-columns:1fr}aside{border-right:0;border-bottom:1px solid var(--line)}}
</style></head><body>
<aside>
<h1>__TITLE__</h1><small>__INFO__</small>
<h2>View</h2>
<div class="chips" id="views"></div>
<label id="axisPick" style="margin-top:8px">Axis to step along<select id="along"></select></label>
<h2>Text</h2>
<select id="sample"></select>
<div class="row" style="margin-top:8px"><span><b>Size</b><i>px</i></span><input type="range" id="size" min="8" max="320" value="72"><input type="number" id="sizeN" min="8" max="600" value="72"></div>
<label class="check"><input type="checkbox" id="auto"> Optical size follows size</label>
<h2>Style</h2>
<div class="chips" id="presets"></div>
<div id="main" style="margin-top:10px"></div>
<details><summary>Fine-tuning axes</summary><div id="fine"></div></details>
<h2>Spot problems</h2>
<label>Compare with an older version<select id="old"></select></label>
<label style="margin:6px 0 8px">Show it<select id="how"><option value="under">underneath, in red</option><option value="above">as a line above, in red</option></select></label>
<label class="check"><input type="checkbox" id="nokern"> Same text without kerning underneath, in red</label>
<h2>Features</h2>
<label class="check"><input type="checkbox" id="kern" checked> Kerning</label>
<label class="check"><input type="checkbox" id="liga" checked> Ligatures (joined її)</label>
<label class="check"><input type="checkbox" id="ss01"> Four dots in її (ss01)</label>
<label class="check"><input type="checkbox" id="dark"> Dark background</label>
<h2>CSS for this style</h2><div class="css" id="css"></div>
</aside>
<main><div id="warn" style="display:none;background:var(--red);color:#fff;padding:10px 14px;border-radius:8px;margin:0 0 20px;font-size:14px">The font did not load, so this text is in another font. Open this file in a normal browser (Chrome, Edge, Firefox) from its folder next to the font, or write the page with <code>tools\tester.py --embed</code>, which puts the font inside the page.</div><div id="out"></div></main>
<script>
const AXES=__AXES__, SAMPLES=__SAMPLES__, OLD=__OLD__;
const VIEWS=["Text","Sizes","Along an axis","Weights and widths","Letter by letter"];
const PRESETS={"Regular":{},"Round":{ROND:100},"Sharp":{ROND:0},"Display 600":{ROND:100,wght:600,opsz:144},"Thin":{wght:100},"Black":{wght:1000},
  "Narrow":{wdth:25},"Wide":{wdth:151},"Black display":{wght:1000,opsz:144},"Thin display":{wght:100,opsz:144},"Narrow Black display":{wght:1000,opsz:144,wdth:25},"Italic":{slnt:-10}};
const $=id=>document.getElementById(id), state={view:"Text",axes:{}}, custom={};
for(const a of AXES) state.axes[a.tag]=a.tag==="ROND"?a.max:a.def;
const clamp=(a,v)=>Math.min(a.max,Math.max(a.min,v));
function settings(over={}){const v={...state.axes,...over};return AXES.map(a=>`"${a.tag}" ${+(+v[a.tag]).toFixed(2)}`).join(", ")}
function features(kern){return `"kern" ${kern?1:0}, "liga" ${$("liga").checked?1:0}, "ss01" ${$("ss01").checked?1:0}`}
function block(text,o={}){                      // o: size, axes, tag, edit
  const size=o.size||+$("size").value, axes={...(o.axes||{})};
  if($("auto").checked&&!("opsz" in axes)){const a=AXES.find(a=>a.tag==="opsz"); if(a) axes.opsz=clamp(a,size*0.75)}
  const b=document.createElement("div"); b.className="block"; b.lang=SAMPLES[$("sample").value][0]||"en";
  if(o.tag){const t=document.createElement("div"); t.className="tag"; t.textContent=o.tag; b.append(t)}
  const w=document.createElement("div"); w.style.position="relative";
  const css=(el,kern)=>{el.style.fontSize=size+"px"; el.style.lineHeight=size>40?"1.12":"1.4"; el.style.fontVariationSettings=settings(axes); el.style.fontFeatureSettings=features(kern); el.style.fontOpticalSizing="none"};
  const old=OLD[$("old").value], under=[]; if(old) under.push([$("how").value==="above"?"above":"u",$("kern").checked,"Old"+$("old").value]); if($("nokern").checked) under.push(["u",false,"New"]);
  for(const [c,k,f] of under){const u=document.createElement("div"); u.className="t "+c; u.textContent=text; css(u,k); u.style.fontFamily=f+",sans-serif"; (c==="above"?b:w).append(u)}
  const t=document.createElement("div"); t.className="t"; t.textContent=text; css(t,$("kern").checked);
  if(o.edit){t.contentEditable="plaintext-only"; t.spellcheck=false; t.addEventListener("input",()=>{custom[$("sample").value]=t.innerText; b.querySelectorAll(".u,.above").forEach(u=>u.textContent=t.innerText)})}
  w.append(t); b.append(w); return b}
function text(){const k=$("sample").value; return custom[k]??SAMPLES[k][1]}
function firstLine(){return text().split("\n")[0].slice(0,70)}
function byLetter(){
  const k=$("sample").value, uk=/Ukrainian|Български/.test(k)||SAMPLES[k][0]==="uk";
  const up=uk?"АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ":"ABCDEFGHIJKLMNOPQRSTUVWXYZ", lo=uk?"абвгґдеєжзиіїйклмнопрстуфхцчшщьюя":"abcdefghijklmnopqrstuvwxyz";
  const [H,O,n,o]=uk?["Н","О","н","о"]:["H","O","n","o"];
  return [...lo].map(c=>n+n+c+n+n+o+c+o+o).join(" ")+"\n\n"+[...up].map(c=>H+H+c+H+H+O+c+O+O).join(" ")+"\n\n"+[...up].map(c=>c+n+n+" "+c+o+o).join(" ")}
function draw(){
  const out=$("out"); out.textContent=""; $("axisPick").style.display=state.view==="Along an axis"?"block":"none";
  if(state.view==="Text") out.append(block(text(),{edit:true}));
  if(state.view==="Sizes") for(const s of [144,96,72,48,36,24,18,14,12,10]) out.append(block(s>40?firstLine():text(),{size:s,tag:s+" px"}));
  if(state.view==="Along an axis"){const a=AXES.find(a=>a.tag===$("along").value), n=9;
    for(let i=0;i<n;i++){const v=a.min+(a.max-a.min)*i/(n-1); out.append(block(firstLine(),{axes:{[a.tag]:v},tag:`${a.name} ${+v.toFixed(1)}`+(Math.abs(v-a.def)<1e-6?" (default)":"")}))}}
  if(state.view==="Weights and widths"){const g=document.createElement("div"); g.className="grid"; g.style.gridTemplateColumns="repeat(3,minmax(0,1fr))";
    const size=Math.min(+$("size").value,64), W=AXES.find(a=>a.tag==="wght"), D=AXES.find(a=>a.tag==="wdth");
    for(const w of [100,400,700,1000]) for(const d of [D.min,D.def,D.max]) g.append(block(firstLine().slice(0,26),{size,axes:{wght:clamp(W,w),wdth:d},tag:`weight ${w}, width ${d}`}));
    out.append(g)}
  if(state.view==="Letter by letter") out.append(block(byLetter(),{size:Math.min(+$("size").value,60)}));
  for(const a of AXES){const r=$("r_"+a.tag); r.classList.toggle("changed",Math.abs(state.axes[a.tag]-a.def)>1e-6)}
  $("css").textContent=`font-variation-settings: ${settings()}; font-feature-settings: ${features($("kern").checked)};`;
  document.body.classList.toggle("dark",$("dark").checked); remember()}
const FLAGS=["auto","nokern","kern","liga","ss01","dark"];
function remember(){                            // the address keeps the settings, so a style can be bookmarked or sent
  const q=new URLSearchParams({view:VIEWS.indexOf(state.view),text:Object.keys(SAMPLES).indexOf($("sample").value),size:$("size").value,along:$("along").value});
  if($("old").value!=="") {q.set("old",$("old").value); q.set("how",$("how").value)}
  for(const a of AXES) if(Math.abs(state.axes[a.tag]-a.def)>1e-6) q.set(a.tag,+state.axes[a.tag].toFixed(2));
  for(const f of FLAGS) if($(f).checked!==$(f).defaultChecked) q.set(f,$(f).checked?1:0);
  history.replaceState(null,"","#"+q)}
function recall(){
  const q=new URLSearchParams(location.hash.slice(1)); if(![...q].length) return;
  if(VIEWS[q.get("view")]) state.view=VIEWS[q.get("view")]; const k=Object.keys(SAMPLES)[q.get("text")]; if(k) $("sample").value=k;
  if(q.get("size")){$("size").value=q.get("size"); $("sizeN").value=q.get("size")} if(q.get("along")) $("along").value=q.get("along");
  if(OLD[q.get("old")]) $("old").value=q.get("old"); if(q.get("how")) $("how").value=q.get("how");
  for(const a of AXES) setAxis(a.tag,q.has(a.tag)?q.get(a.tag):a.def);
  for(const f of FLAGS) if(q.has(f)&&!$(f).disabled) $(f).checked=q.get(f)==="1";
  [...$("views").children].forEach(x=>x.classList.toggle("on",x.textContent===state.view))}
function setAxis(tag,v){const a=AXES.find(a=>a.tag===tag); v=clamp(a,+v); state.axes[tag]=v; $("s_"+tag).value=v; $("n_"+tag).value=+v.toFixed(2)}
for(const a of AXES){
  const r=document.createElement("div"); r.className="row"; r.id="r_"+a.tag;
  r.innerHTML=`<span><b>${a.name}</b><i>${a.tag} · ${a.min} to ${a.max}, default ${a.def}</i></span><input type="range" id="s_${a.tag}" min="${a.min}" max="${a.max}" step="${(a.max-a.min)>50?1:0.1}"><input type="number" id="n_${a.tag}" min="${a.min}" max="${a.max}" step="any">`;
  (a.main?$("main"):$("fine")).append(r);
  r.querySelector("span").title="Double-click to reset"; r.querySelector("span").ondblclick=()=>{setAxis(a.tag,a.def);draw()};
  for(const el of r.querySelectorAll("input")) el.oninput=()=>{if(a.tag==="opsz")$("auto").checked=false; setAxis(a.tag,el.value);draw()};
  setAxis(a.tag,state.axes[a.tag]); $("along").add(new Option(`${a.name} (${a.tag})`,a.tag))}
$("along").value="wght";
for(const v of VIEWS){const b=document.createElement("button"); b.textContent=v; b.onclick=()=>{state.view=v;[...$("views").children].forEach(x=>x.classList.toggle("on",x===b));draw()}; if(v===state.view)b.className="on"; $("views").append(b)}
for(const [name,p] of Object.entries(PRESETS)){if(Object.keys(p).some(t=>!AXES.find(a=>a.tag===t)))continue;
  const b=document.createElement("button"); b.textContent=name; b.onclick=()=>{const keep=name==="Round"||name==="Sharp"; for(const a of AXES){if(keep&&a.tag!=="ROND")continue; if(a.tag==="ROND"&&!("ROND" in p))continue; setAxis(a.tag,p[a.tag]??a.def)} if("opsz" in p)$("auto").checked=false; draw()}; $("presets").append(b)}
for(const k of Object.keys(SAMPLES)) $("sample").add(new Option(k,k));
$("size").oninput=()=>{$("sizeN").value=$("size").value;draw()}; $("sizeN").oninput=()=>{$("size").value=$("sizeN").value;draw()};
$("old").add(new Option("nothing","")); OLD.forEach((o,i)=>$("old").add(new Option(o.name,i)));
for(const id of ["sample","auto","old","how","nokern","kern","liga","ss01","dark","along"]) $(id).onchange=draw;
recall(); draw();
document.fonts.load('40px New','Hї').then(f=>{$("warn").style.display=f.length?"none":"block"; draw()},()=>{$("warn").style.display="block"});
</script></body></html>
"""

FIXED = [("before the Latin kerning repair", "robo-round/reference/RoboRound-before-latin-kerning.ttf"),
         ("original Roboto Flex (always sharp)", "robo-round/reference/RobotoFlex.ttf")]

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("font", nargs="?", default="build/RoboRound-ROND.ttf"); ap.add_argument("--versions", default="build/versions", help="folder with older builds")
    ap.add_argument("--out", default="build/tester.html")
    ap.add_argument("--embed", action="store_true", help="put the font inside the page (one file of about 6 MB that works anywhere; older versions are left out)")
    a = ap.parse_args(); f = TTFont(a.font); here = os.path.dirname(os.path.abspath(a.out))
    url = lambda p: os.path.relpath(os.path.abspath(p), here).replace(os.sep, "/").replace(" ", "%20") + f"?v={int(os.path.getmtime(p))}"
    axes = [{"tag": x.axisTag, "min": x.minValue, "def": x.defaultValue, "max": x.maxValue, "name": NAMES.get(x.axisTag, x.axisTag), "main": x.axisTag in MAIN}
            for x in f["fvar"].axes]
    axes.sort(key=lambda x: MAIN.index(x["tag"]) if x["main"] else 99)
    kept = sorted(glob.glob(os.path.join(a.versions, "*.ttf")), reverse=True)           # newest first: the names start with the date
    old = [] if a.embed else [("build of " + os.path.basename(p)[:-4], p) for p in kept] + [(n, p) for n, p in FIXED if os.path.exists(p)]
    if a.embed:
        with open(a.font, "rb") as x: data = "data:font/ttf;base64," + base64.b64encode(x.read()).decode()
        url = lambda p: data
    faces = "\n".join(f'@font-face{{font-family:Old{i};src:url("{url(p)}")}}' for i, (_, p) in enumerate(old))
    name = f["name"].getDebugName(4) or f["name"].getDebugName(1)
    info = f"{name}, version {f['head'].fontRevision:.3f}. {len(f.getGlyphOrder())} glyphs, {len(axes)} axes. Double-click an axis name to reset it."
    page = PAGE
    for key, value in (("__TITLE__", f["name"].getDebugName(1)), ("__INFO__", info), ("__FONT__", url(a.font)), ("__OLDFACES__", faces),
                       ("__AXES__", json.dumps(axes)), ("__SAMPLES__", json.dumps(SAMPLES, ensure_ascii=False)), ("__OLD__", json.dumps([{"name": n} for n, _ in old], ensure_ascii=False))):
        page = page.replace(key, value)
    with open(a.out, "w", encoding="utf-8", newline="\n") as o: o.write(page)
    print(f"{a.out} written: open it in a browser ({len(old)} older versions to compare with)")

if __name__ == "__main__":
    main()
