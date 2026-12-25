"""Build a blind scoring page: python bench/review.py choose

Opens in any browser. Methods and models are hidden and the order is mixed.
Scores are kept in the browser. "Save scores" downloads scores.json; put it in the run folder.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
from report import load  # noqa: E402

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Score the videos</title>
<style>
body{font:16px/1.5 system-ui;margin:0;background:#101418;color:#f4f1ea}main{max-width:900px;margin:auto;padding:20px}
video{width:100%;max-height:60vh;background:#000;border-radius:10px}h1{font-size:20px;margin:0 0 4px}ul{margin:6px 0 14px;color:#b9c2cc}
button{font:inherit;padding:10px 16px;border-radius:8px;border:1px solid #46525e;background:#1e262e;color:inherit;cursor:pointer}
button:focus-visible{outline:3px solid #58c4dd}button[aria-pressed=true]{background:#58c4dd;color:#101418;border-color:#58c4dd}
.row{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.good[aria-pressed=true]{background:#83c167}.bad[aria-pressed=true]{background:#fc6255}
#count{color:#9aa5b1}</style>
<main><div id="count"></div><h1 id="prompt"></h1><div>It should show:</div><ul id="must"></ul>
<video id="v" controls autoplay muted loop></video>
<div class="row"><button class="good" id="good">Good enough to share (G)</button><button class="bad" id="bad">Not good (B)</button></div>
<div class="row" id="why" aria-label="What is wrong"></div>
<div class="row"><button id="prev">Back</button><button id="next">Next</button><button id="save">Save scores</button></div></main>
<script>
const ITEMS=__ITEMS__,KEY="claw-review-__NAME__",REASONS=["Wrong facts","Does not match the prompt","Hard to read","Messy layout","Boring, mostly text","Confusing"];
let S=JSON.parse(localStorage.getItem(KEY)||"{}"),i=Math.max(0,ITEMS.findIndex(x=>!S[x.id]));const $=id=>document.getElementById(id);
const put=()=>localStorage.setItem(KEY,JSON.stringify(S));
function draw(){const x=ITEMS[i],s=S[x.id]||{};$("count").textContent=`Video ${i+1} of ${ITEMS.length}, ${Object.values(S).filter(v=>"good" in v).length} scored`;
$("prompt").textContent=x.prompt;$("must").replaceChildren(...x.must.map(t=>Object.assign(document.createElement("li"),{textContent:t})));
if($("v").dataset.src!==x.video){$("v").dataset.src=x.video;$("v").src=x.video}
$("good").setAttribute("aria-pressed",s.good===true);$("bad").setAttribute("aria-pressed",s.good===false);
$("why").replaceChildren(...(s.good===false?REASONS:[]).map(r=>{const b=document.createElement("button");b.textContent=r;b.setAttribute("aria-pressed",(s.why||[]).includes(r));
b.onclick=()=>{const w=new Set(s.why||[]);w.has(r)?w.delete(r):w.add(r);S[x.id]={...s,why:[...w]};put();draw()};return b}))}
function mark(g){const id=ITEMS[i].id;S[id]={...S[id],good:g};put();draw()}
function go(n){i=Math.min(ITEMS.length-1,Math.max(0,i+n));draw()}
$("good").onclick=()=>mark(true);$("bad").onclick=()=>mark(false);$("prev").onclick=()=>go(-1);$("next").onclick=()=>go(1);
$("save").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(S,null,1)],{type:"application/json"}));a.download="scores.json";a.click()};
addEventListener("keydown",e=>{({g:()=>mark(true),b:()=>mark(false),ArrowRight:()=>go(1),ArrowLeft:()=>go(-1)}[e.key]||(()=>{}))()});draw();
</script></html>"""


def main(name: str) -> None:
    folder = ROOT / "bench/runs" / name
    prompts = {p["id"]: p for p in json.loads((ROOT / "bench/prompts.json").read_text("utf-8"))["prompts"]}
    items, key = [], {}
    for row in load(name):
        if not row["video"]:
            continue
        label = f"{row['model']}/{row['method']}/{row['prompt']}/{row['repeat']}"
        code = hashlib.sha256(label.encode()).hexdigest()[:10]
        key[code] = label
        copy = folder / "review" / f"{code}.mp4"  # a neutral file name, so the address does not give the method away
        copy.parent.mkdir(exist_ok=True)
        if not copy.exists():
            copy.write_bytes(Path(row["video"]).read_bytes())
        items.append({"id": code, "video": f"review/{code}.mp4", "prompt": prompts[row["prompt"]]["prompt"],
                      "must": prompts[row["prompt"]]["must_show"]})
    random.Random(name).shuffle(items)
    data = json.dumps(items, ensure_ascii=False).replace("<", "\\u003c")
    (folder / "review.html").write_text(PAGE.replace("__ITEMS__", data).replace("__NAME__", name), "utf-8")
    (folder / "review-key.json").write_text(json.dumps(key, indent=1), "utf-8")
    print(f"{len(items)} videos: {folder / 'review.html'}")


if __name__ == "__main__":
    main(sys.argv[1])
