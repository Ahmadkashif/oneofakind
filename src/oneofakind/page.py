"""The demo page: a crowd of a hundred, where the ones who can be picked out light up."""
import json
import random
from html import escape

CSS = """
:root{--ink:#2b1640;--dim:#6d5a80;--bg:#f3eafa;--card:#fff;--hot:#d6126b;--calm:#d9c8e8;--line:#e2d3ee}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Optima,Candara,"Noto Sans","Segoe UI",sans-serif}
main{max-width:920px;margin:0 auto;padding:36px 20px 60px}h1{font-size:clamp(28px,5.2vw,46px);line-height:1.1;margin:0 0 12px;max-width:17em}
h2{font-size:21px;margin:44px 0 8px}p{margin:0 0 12px;max-width:42em}.tag{color:var(--hot);font-weight:700;margin:0 0 10px}
.card{background:var(--card);border-radius:22px;padding:22px;margin:16px 0}
.crowd{display:block;width:100%;height:auto;margin:6px 0 10px}.crowd g{fill:var(--calm);transition:fill .3s}.crowd .hot{fill:var(--hot)}
.pick{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center}.pick input{flex:1 1 220px;min-width:0;accent-color:var(--hot);height:28px}.pick label{font-weight:700}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:14px 0 10px}.facts dt{font-size:14px;color:var(--dim);line-height:1.3}.facts dd{margin:0;font-size:31px;font-weight:700;line-height:1.2}.facts .real{color:var(--hot)}
.blurs{margin:0;padding:0;list-style:none;}.blurs li{padding:4px 0;border-bottom:1px solid var(--line)}.blurs li{color:var(--dim)}.blurs .on{color:var(--ink)}.blurs b{display:inline-block;min-width:8.5em}
.key{font-size:14.5px;color:var(--dim)}footer{margin-top:44px;font-size:14px;color:var(--dim)}
@media(max-width:560px){.card{padding:16px 13px;border-radius:16px}.facts{gap:9px}.facts dd{font-size:24px}.facts dt{font-size:13px}}
"""

JS = """
const D=%s,O=%s,s=document.getElementById('step'),$=i=>document.getElementById(i),P=[...document.querySelectorAll('.crowd g')];
function go(){const d=D[s.value],n=Math.round(d.truth*100);O.forEach((p,i)=>P[p].classList.toggle('hot',i<n));
for(const k of ['alone','estimate','truth'])$(k).textContent=(d[k]*100).toFixed(d[k]<.1?1:0)+'%%';
$('blurs').replaceChildren(...d.columns.map(([n,t])=>{const l=document.createElement('li'),b=document.createElement('b');b.textContent=n;l.append(b,t);l.className=t=='as it is'?'':'on';return l}))}
s.addEventListener('input',go);go();
"""


def person(i):
    x, y = 20 + (i % 20) * 40 + (20 if i // 20 % 2 else 0), 16 + (i // 20) * 48
    return f'<g><circle cx="{x}" cy="{y}" r="8"/><path d="M{x - 13} {y + 26}a13 15 0 0 1 26 0z"/></g>'


def build(steps, names, n, everyone):
    order = list(range(100))
    random.Random(4).shuffle(order)
    first, last = steps[0], steps[-1]
    data = json.dumps(steps).replace("<", "\\u003c")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>oneofakind</title><style>{CSS}</style><main>
<p class="tag">oneofakind</p>
<h1>No names in the table. Still, {first["truth"]:.0%} of these people are one of a kind.</h1>
<p>Nobody else among {everyone:,} has the same {escape(", ".join(names[:-1]))} and {escape(names[-1])}. Someone who knows those facts about a person could find that person's row.</p>
<div class="card">
<svg class="crowd" viewBox="0 0 820 240" role="img" aria-label="A crowd of one hundred people. Those who are one of a kind are lit up.">{"".join(person(i) for i in range(100))}</svg>
<div class="pick"><label for="step">Blur more</label><input id="step" type="range" min="0" max="{len(steps) - 1}" value="0"></div>
<dl class="facts"><div><dt>Alone in the sample</dt><dd id="alone"></dd></div><div><dt>Alone among everyone, our estimate</dt><dd id="estimate"></dd></div><div><dt>Alone among everyone, counted</dt><dd id="truth" class="real"></dd></div></dl>
<ul class="blurs" id="blurs"></ul></div>
<p class="key">The crowd stands for the {n:,} people in the sample. Lit up: one of a kind among everyone, counted in the full table.</p>
<h2>Why an estimate?</h2>
<p>You often hold only a sample. Here, {first["alone"]:.0%} of rows look one of a kind in the sample, but many of them have a double among the people you can't see. The tool saw only the sample and said {first["estimate"]:.0%}. The full table says {first["truth"]:.0%}.</p>
<h2>What the blurs do</h2>
<p>Move the slider to the right. Each step picks the blur that hides most people for the detail it costs. At the end, {last["truth"]:.1%} are still one of a kind. The goal was 5% or less.</p>
<footer>From Adult, a table drawn from a US census of 1994, UCI Machine Learning Repository, CC BY 4.0. This page holds counts only, no rows from the table.</footer>
</main><script>{JS % (data, json.dumps(order))}</script></html>
"""
