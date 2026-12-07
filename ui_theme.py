"""
ui_theme.py  -  DiaCare shared design system (v2: peach / lavender / teal).
Put this file in the project ROOT (next to app.py).
Backgrounds are generated SVG art embedded in the CSS, so no image files or internet needed.
"""
import math
import random
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

# ------------------------------------------------------------------
# PALETTE
# ------------------------------------------------------------------
PEACH, PEACH_L = "#F4A98B", "#FFE3D4"
LAV, LAV_D, LAV_L = "#A18BD0", "#6B52A0", "#EBE3FA"
TEAL, TEAL_D, TEAL_L = "#5DB5A8", "#2F8F89", "#DDF3EE"
INK, MUTED = "#2F2640", "#6C6180"


# ------------------------------------------------------------------
# GENERATED BACKGROUND ART (one per page)
# ------------------------------------------------------------------
_GRAIN = (
    '<filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix values="0 0 0 0 .45  0 0 0 0 .38  0 0 0 0 .55  0 0 0 .45 0"/></filter>'
)


def _wrap(inner, defs=""):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">'
        f"<defs>{_GRAIN}{defs}</defs>{inner}"
        '<rect width="1600" height="1000" filter="url(#n)" opacity=".30"/></svg>'
    )


def _bg_home():
    defs = '<filter id="b"><feGaussianBlur stdDeviation="90"/></filter>'
    inner = (
        f'<rect width="1600" height="1000" fill="#FFF8F3"/>'
        f'<g filter="url(#b)">'
        f'<circle cx="220" cy="140" r="330" fill="{PEACH}" opacity=".75"/>'
        f'<circle cx="1380" cy="180" r="360" fill="{LAV}" opacity=".70"/>'
        f'<circle cx="1050" cy="880" r="400" fill="{TEAL}" opacity=".65"/>'
        f'<circle cx="150" cy="900" r="260" fill="{LAV}" opacity=".45"/></g>'
    )
    return _wrap(inner, defs)


def _bg_retina():
    parts = [f'<rect width="1600" height="1000" fill="#F8F5FF"/>']
    for i, r in enumerate(range(40, 760, 44)):
        col = TEAL if i % 2 else LAV
        parts.append(f'<circle cx="1250" cy="330" r="{r}" fill="none" stroke="{col}" stroke-width="1.6" opacity="{max(.15, .75 - r/1000):.2f}"/>')
    for i, r in enumerate(range(30, 420, 38)):
        col = PEACH if i % 2 else TEAL
        parts.append(f'<circle cx="170" cy="820" r="{r}" fill="none" stroke="{col}" stroke-width="1.5" opacity="{max(.15, .7 - r/700):.2f}"/>')
    parts.append(f'<circle cx="1250" cy="330" r="46" fill="{PEACH}" opacity=".55"/>')
    return _wrap("".join(parts))


def _bg_nutrition():
    rnd = random.Random(7)
    parts = [f'<rect width="1600" height="1000" fill="#FFF7F1"/>']
    cols = [PEACH, TEAL, LAV, "#F8CDB8", "#9ED8CC"]
    for _ in range(46):
        x, y, r = rnd.randint(0, 1600), rnd.randint(0, 1000), rnd.randint(14, 90)
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{rnd.choice(cols)}" opacity="{rnd.uniform(.18,.5):.2f}"/>')
    for _ in range(14):  # leaf shapes
        x, y, a = rnd.randint(0, 1600), rnd.randint(0, 1000), rnd.randint(0, 180)
        parts.append(
            f'<ellipse cx="{x}" cy="{y}" rx="{rnd.randint(40,90)}" ry="{rnd.randint(14,30)}" '
            f'fill="{rnd.choice([TEAL, TEAL_D])}" opacity=".28" transform="rotate({a} {x} {y})"/>'
        )
    return _wrap("".join(parts))


def _bg_routine():
    parts = [f'<rect width="1600" height="1000" fill="#F9F6FF"/>']
    cols = [LAV, TEAL, PEACH]
    for k in range(18):
        y0 = 120 + k * 46
        pts = []
        for x in range(0, 1661, 40):
            y = y0 + 38 * math.sin(x / 210 + k * .42) + 18 * math.sin(x / 90 + k)
            pts.append(f"{x},{y:.0f}")
        parts.append(
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{cols[k % 3]}" '
            f'stroke-width="1.8" opacity="{.55 - k*.02:.2f}"/>'
        )
    return _wrap("".join(parts))


def _bg_lifestyle():
    parts = [f'<rect width="1600" height="1000" fill="#F5FBF8"/>']
    cols = [TEAL, LAV, PEACH]
    for (cx, cy) in [(380, 330), (1220, 700)]:
        for k in range(1, 15):
            pts = []
            for a in range(0, 361, 10):
                t = math.radians(a)
                r = k * 30 * (1 + .14 * math.sin(3 * t + k * .3) + .08 * math.sin(5 * t + 1.3))
                pts.append(f"{cx + r*math.cos(t):.0f},{cy + r*math.sin(t)*.85:.0f}")
            parts.append(
                f'<polygon points="{" ".join(pts)}" fill="none" stroke="{cols[k % 3]}" '
                f'stroke-width="1.6" opacity="{max(.18, .8 - k*.04):.2f}"/>'
            )
    return _wrap("".join(parts))


_BG = {
    "Home": _bg_home,
    "DiaRetina": _bg_retina,
    "Smart Nutrition": _bg_nutrition,
    "Routine Manager": _bg_routine,
    "Lifestyle Companion": _bg_lifestyle,
}


def _data_uri(svg):
    return "data:image/svg+xml;utf8," + quote(svg)


def set_page_bg(page, opacity=0.55):
    """Fixed, low-opacity abstract background for the given page name."""
    svg = _BG.get(page, _bg_home)()
    st.markdown(
        f"""<style>
        .stApp::before{{
          content:""; position:fixed; inset:0; z-index:0; pointer-events:none;
          background:url("{_data_uri(svg)}") center/cover no-repeat; opacity:{opacity};
        }}
        </style>""",
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------
# GLOBAL CSS
# ------------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root{{
  --peach:{PEACH}; --peach-l:{PEACH_L};
  --lav:{LAV}; --lav-d:{LAV_D}; --lav-l:{LAV_L};
  --teal:{TEAL}; --teal-d:{TEAL_D}; --teal-l:{TEAL_L};
  --ink:{INK}; --muted:{MUTED};
  --glass:rgba(255,255,255,.68); --line:rgba(161,139,208,.26);
  --shadow:0 10px 30px rgba(107,82,160,.10);
  --grad:linear-gradient(120deg,{LAV},{PEACH});
}}

html, body, [class*="css"], .stApp {{ font-family:'Plus Jakarta Sans',sans-serif !important; }}
h1,h2,h3,h4 {{ font-family:'Space Grotesk','Plus Jakarta Sans',sans-serif !important; letter-spacing:-.02em; color:var(--ink) !important; }}

.stApp{{ background:#FFF8F3; color:var(--ink); }}
[data-testid="stAppViewContainer"], .stApp > header{{ background:transparent !important; position:relative; z-index:1; }}
.block-container{{ max-width:1180px; padding-top:2rem; padding-bottom:4rem; animation:fadeUp .6s ease both; }}
header[data-testid="stHeader"]{{ background:transparent; }}

@keyframes fadeUp{{ from{{opacity:0; transform:translateY(14px)}} to{{opacity:1; transform:none}} }}
@keyframes floaty{{ 0%,100%{{transform:translateY(0)}} 50%{{transform:translateY(-10px)}} }}
@keyframes shine{{ to{{background-position:200% center}} }}
@keyframes pulse{{ 0%{{box-shadow:0 0 0 0 rgba(93,181,168,.6)}} 70%{{box-shadow:0 0 0 10px rgba(93,181,168,0)}} 100%{{box-shadow:0 0 0 0 rgba(93,181,168,0)}} }}

/* ================= SIDEBAR: dusty lavender -> teal, slightly dark pastel ================= */
section[data-testid="stSidebar"]{{
  background:linear-gradient(175deg,#7B6AAE 0%,#6A7FB0 45%,#4E9C95 100%) !important;
  border-right:none; box-shadow:6px 0 30px rgba(79,70,120,.25);
}}
section[data-testid="stSidebar"] > div{{ background:transparent !important; }}
section[data-testid="stSidebar"] h1{{ font-size:1.6rem; color:#fff !important; }}
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{{ color:rgba(255,255,255,.92) !important; }}
section[data-testid="stSidebar"] hr{{ border-color:rgba(255,255,255,.25) !important; }}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg{{ color:#fff; }}

section[data-testid="stSidebar"] div[role="radiogroup"]{{ gap:8px; margin-top:8px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label{{
  background:rgba(255,255,255,.10); padding:12px 16px; border-radius:16px;
  border:1px solid rgba(255,255,255,.14); transition:all .25s ease; cursor:pointer; width:100%;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover{{
  background:rgba(255,255,255,.22); transform:translateX(5px);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked){{
  background:linear-gradient(120deg,#FFD3BF,{PEACH}); border-color:transparent;
  box-shadow:0 10px 22px rgba(60,40,90,.30);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) *{{ color:#3B2A4D !important; font-weight:700; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child{{ display:none; }}
/* nav icons (labels unchanged, so routing is untouched) */
section[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-child(1)::before{{ content:"🏠"; margin-right:10px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-child(2)::before{{ content:"👁️"; margin-right:10px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-child(3)::before{{ content:"🥗"; margin-right:10px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-child(4)::before{{ content:"⏰"; margin-right:10px; }}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:nth-child(5)::before{{ content:"🧘"; margin-right:10px; }}

/* ================= buttons ================= */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button{{
  background:linear-gradient(120deg,{LAV},#B9A6E0); color:#fff; border:none;
  border-radius:999px; padding:.6rem 1.5rem; font-weight:600;
  box-shadow:0 8px 20px rgba(107,82,160,.25); transition:all .25s ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover{{
  background:linear-gradient(120deg,{PEACH},#F7BBA2); transform:translateY(-2px) scale(1.02);
  box-shadow:0 14px 28px rgba(244,169,139,.45); color:#3B2A4D; border:none;
}}
.stButton > button:active{{ transform:scale(.97); }}

/* ================= metrics / cards ================= */
div[data-testid="stMetric"]{{
  background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--line);
  border-radius:20px; padding:18px 20px; box-shadow:var(--shadow); transition:all .25s ease;
  border-top:3px solid var(--teal);
}}
div[data-testid="stMetric"]:hover{{ transform:translateY(-4px); box-shadow:0 18px 36px rgba(107,82,160,.18); }}
div[data-testid="stMetricValue"]{{ font-family:'Space Grotesk',sans-serif; font-weight:700; color:{TEAL_D}; }}
div[data-testid="stMetricLabel"]{{ color:var(--muted); font-weight:600; }}

div[data-testid="stAlert"]{{ border-radius:16px; border:1px solid var(--line); backdrop-filter:blur(8px); }}
div[data-testid="stExpander"]{{ background:var(--glass); border:1px solid var(--line) !important; border-radius:18px; }}
div[data-testid="stForm"]{{ background:var(--glass); border:1px solid var(--line); border-radius:22px; padding:22px; box-shadow:var(--shadow); backdrop-filter:blur(8px); }}
div[data-testid="stDataFrame"]{{ border-radius:16px; overflow:hidden; border:1px solid var(--line); }}
div[data-testid="stVerticalBlockBorderWrapper"]{{ border-radius:20px; }}

/* ================= inputs ================= */
.stTextInput input, .stTextArea textarea, .stNumberInput input, div[data-baseweb="select"] > div{{
  border-radius:14px !important; border:1px solid var(--line) !important; background:rgba(255,255,255,.85) !important; transition:all .2s ease;
}}
.stTextInput input:focus, .stTextArea textarea:focus, .stNumberInput input:focus{{
  border-color:var(--teal) !important; box-shadow:0 0 0 4px rgba(93,181,168,.20) !important;
}}

/* ================= tabs as pills ================= */
.stTabs [data-baseweb="tab-list"]{{ gap:8px; background:var(--glass); padding:6px; border-radius:999px; border:1px solid var(--line); width:fit-content; backdrop-filter:blur(8px); }}
.stTabs [data-baseweb="tab"]{{ border-radius:999px; padding:8px 18px; height:auto; font-weight:600; color:var(--muted); }}
.stTabs [aria-selected="true"]{{ background:linear-gradient(120deg,{TEAL},#7CCBBF); color:#fff !important; box-shadow:0 6px 16px rgba(47,143,137,.30); }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"]{{ display:none; }}

/* ================= hero ================= */
.hero{{
  position:relative; overflow:hidden; padding:48px 46px; border-radius:30px;
  background:linear-gradient(125deg, rgba(255,227,212,.92), rgba(235,227,250,.92) 55%, rgba(221,243,238,.92));
  border:1px solid var(--line); box-shadow:var(--shadow); margin-bottom:26px;
}}
.hero .blob{{ position:absolute; border-radius:50%; filter:blur(40px); opacity:.6; animation:floaty 7s ease-in-out infinite; }}
.hero .b1{{ width:230px; height:230px; background:{PEACH}; right:-40px; top:-60px; }}
.hero .b2{{ width:190px; height:190px; background:{TEAL}; right:170px; bottom:-90px; animation-delay:-3s; }}
.hero .b3{{ width:150px; height:150px; background:{LAV}; right:330px; top:-70px; animation-delay:-5s; }}
.hero .pill{{ display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:999px; background:rgba(255,255,255,.8); border:1px solid var(--line); font-size:.8rem; font-weight:600; color:{TEAL_D}; position:relative; }}
.hero .dot{{ width:8px; height:8px; border-radius:50%; background:{TEAL}; animation:pulse 2s infinite; }}
.hero h1{{ font-size:3.1rem; line-height:1.08; margin:16px 0 10px; position:relative; }}
.grad{{ background:linear-gradient(90deg,{LAV_D},#E58F6E,{TEAL_D},{LAV_D}); background-size:200% auto; -webkit-background-clip:text; background-clip:text; color:transparent !important; animation:shine 6s linear infinite; }}
.hero p{{ color:var(--muted); font-size:1.08rem; max-width:560px; position:relative; }}

/* ================= feature cards ================= */
.fgrid{{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:16px; margin:6px 0 26px; }}
.fcard{{ background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--line); border-radius:22px; padding:22px; box-shadow:var(--shadow); transition:all .3s ease; animation:fadeUp .6s ease both; position:relative; overflow:hidden; }}
.fcard::after{{ content:""; position:absolute; inset:0; background:linear-gradient(120deg,transparent 30%,rgba(255,255,255,.75),transparent 70%); transform:translateX(-120%); transition:transform .7s ease; }}
.fcard:hover{{ transform:translateY(-6px); box-shadow:0 20px 40px rgba(107,82,160,.2); border-color:rgba(93,181,168,.6); }}
.fcard:hover::after{{ transform:translateX(120%); }}
.fcard .ic{{ width:46px; height:46px; display:grid; place-items:center; font-size:22px; border-radius:14px; background:linear-gradient(135deg,var(--peach-l),var(--teal-l)); }}
.fcard h3{{ font-size:1.05rem; margin:14px 0 6px; }}
.fcard p{{ color:var(--muted); font-size:.88rem; margin:0; line-height:1.5; }}
.fcard:nth-child(2){{ animation-delay:.08s }} .fcard:nth-child(3){{ animation-delay:.16s }} .fcard:nth-child(4){{ animation-delay:.24s }}

.eyebrow{{ font-size:.75rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; color:{TEAL_D}; margin-bottom:4px; }}
hr{{ border-color:var(--line) !important; }}
::-webkit-scrollbar{{ width:8px }} ::-webkit-scrollbar-thumb{{ background:#D2C4EC; border-radius:8px }}
@media (max-width:720px){{ .hero{{ padding:30px 22px }} .hero h1{{ font-size:2.1rem }} }}
</style>
"""

HERO = """
<div class="hero">
  <div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div>
  <span class="pill"><span class="dot"></span> Live &amp; tracking your day</span>
  <h1>Small habits,<br><span class="grad">healthier you.</span></h1>
  <p>Retina screening, smart meals, medication reminders and calm lifestyle tools, all in one place.</p>
</div>
"""

CARDS = """
<div class="fgrid">
  <div class="fcard"><div class="ic">👁️</div><h3>DiaRetina</h3><p>AI retinal screening with simple, multilingual reports.</p></div>
  <div class="fcard"><div class="ic">🥗</div><h3>Smart Nutrition</h3><p>Describe a meal, get calories, carbs and glycemic load.</p></div>
  <div class="fcard"><div class="ic">⏰</div><h3>Routine Manager</h3><p>Prescription-based reminders that reach your phone.</p></div>
  <div class="fcard"><div class="ic">🧘</div><h3>Lifestyle Companion</h3><p>Yoga, food guides and stress-relief games.</p></div>
</div>
"""

LIVE_BAR = """
<style>
 body{margin:0;font-family:'Plus Jakarta Sans',system-ui,sans-serif;background:transparent}
 .bar{display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;
      padding:16px 22px;border-radius:20px;background:rgba(255,255,255,.75);border:1px solid rgba(161,139,208,.26);
      border-left:5px solid #5DB5A8;box-shadow:0 10px 30px rgba(107,82,160,.10);color:#2F2640}
 .g{font-weight:700;font-size:1.05rem}
 .t{font-variant-numeric:tabular-nums;font-weight:700;color:#2F8F89;font-size:1.25rem}
 .d{color:#6C6180;font-size:.82rem}
 .tip{flex:1 1 260px;color:#6C6180;font-size:.9rem;transition:opacity .4s}
</style>
<div class="bar">
  <div><div class="g" id="g">Hey</div><div class="d" id="d"></div></div>
  <div class="tip" id="tip"></div>
  <div class="t" id="t">--:--:--</div>
</div>
<script>
 const tips=["💧 A glass of water before meals helps steady appetite.",
  "🚶 A 10 minute walk after meals is a small win for your sugar levels.",
  "😴 Consistent sleep makes everything else easier.",
  "👁️ Yearly retinal screening is part of diabetes care.",
  "🥣 Pair carbs with protein or fibre for a gentler spike."];
 let i=0; const tip=document.getElementById('tip');
 function tick(){
   const n=new Date(), h=n.getHours();
   document.getElementById('g').textContent=(h<12?'Good morning ☀️':h<17?'Good afternoon 🌤️':h<21?'Good evening 🌆':'Good night 🌙');
   document.getElementById('t').textContent=n.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
   document.getElementById('d').textContent=n.toLocaleDateString([], {weekday:'long',day:'numeric',month:'long'});
 }
 function rot(){ tip.style.opacity=0; setTimeout(()=>{tip.textContent=tips[i++%tips.length];tip.style.opacity=1},350); }
 tick(); rot(); setInterval(tick,1000); setInterval(rot,5000);
</script>
"""


def inject_theme():
    """Inject global CSS. Call once, right after st.set_page_config."""
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    st.markdown(HERO, unsafe_allow_html=True)


def feature_cards():
    st.markdown(CARDS, unsafe_allow_html=True)


def live_bar():
    components.html(LIVE_BAR, height=84)


def eyebrow(text):
    st.markdown(f'<div class="eyebrow">{text}</div>', unsafe_allow_html=True)