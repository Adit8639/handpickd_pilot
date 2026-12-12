import time
from datetime import datetime, timedelta, timezone

import plotly.graph_objects as go
import streamlit as st

for _k, _v in {"theme.base": "light", "theme.primaryColor": "#2D4DB3", "theme.backgroundColor": "#F4F6FB",
               "theme.secondaryBackgroundColor": "#FFFFFF", "theme.textColor": "#0B1533"}.items():
    try:
        st._config.set_option(_k, _v)
    except Exception:
        pass

st.set_page_config(page_title="Handpickd Pilot Desk", page_icon="🌙", layout="wide",
                   initial_sidebar_state="collapsed")

IST = timezone(timedelta(hours=5, minutes=30))
NIGHT, INDIGO, BLUE, TEAL, SAFFRON, LEAF = "#0B1533", "#2D4DB3", "#5B7FE0", "#16A6A0", "#F2A23A", "#22A06B"
RED, AMBER, GREEN, INK, MUTED, LINE, GREY = "#D64545", "#E9A23B", "#22A06B", "#0B1533", "#5D6886", "#E3E8F2", "#C9D0DF"
PLAY_COL = {"A": TEAL, "B": INDIGO, "C": SAFFRON}

# ------------------------------------------------------------------ deck model (same as the calculation sheet)
SHIFT, AOV, CM_PCT, ORDERS_PM = 1200, 550, 0.12, 6
CM = round(AOV * CM_PCT)                      # Rs 66 per order
VALUE_90 = CM * ORDERS_PM * 3                 # Rs 1,188 a kept home brings in over 90 days
COUPON_CAC, COUPON_KEPT = 120 / 0.25 + 150, 0.15
COUPON_CPR = COUPON_CAC / COUPON_KEPT         # Rs 4,200

WAVES = {
    1: dict(conv_a=0.10, fee=1000, kit=True, conv_b=0.24, share=0.13),
    2: dict(conv_a=0.12, fee=500, kit=False, conv_b=0.24, share=0.20),
    3: dict(conv_a=0.13, fee=500, kit=False, conv_b=0.27, share=0.26),
}


def unit_plays(conv_a=0.10, fee=1000, kit=True, conv_b=0.24, share=0.13, shift=SHIFT, d=0.0):
    a_first = 600 * conv_a
    a = dict(staff=3 * 2 * shift, fees=3 * fee, kit=800 if kit else 0, taste=150 * 12, gifts=a_first * 55,
             first=a_first, ret=0.35 + d)
    a["total"] = a["staff"] + a["fees"] + a["kit"] + a["taste"] + a["gifts"]
    b_first = 250 * conv_b
    b = dict(staff=10 * shift, print=2500, gifts=b_first * 140, first=b_first, ret=0.55 + d)
    b["total"] = b["staff"] + b["print"] + b["gifts"]
    c = dict(cards=4 * 8, gifts=55 + 120 * 0.62, ret=0.60 + d)
    c["cac"] = c["cards"] + c["gifts"]
    return a, b, c


def wave_totals(**kw):
    share = kw.get("share", 0.13)
    a, b, c = unit_plays(**kw)
    fa, fb = 8 * a["first"], 2 * b["first"]
    fc = (fa + fb) * share / (1 - share)
    cost = 8 * a["total"] + 2 * b["total"] + c["cac"] * fc
    kept = 8 * a["first"] * a["ret"] + 2 * b["first"] * b["ret"] + fc * c["ret"]
    first = fa + fb + fc
    mix = {"Field shifts": 8 * a["staff"] + 2 * b["staff"], "RWA fees": 8 * a["fees"],
           "Kits and print": 8 * a["kit"] + 2 * b["print"] + fc * c["cards"], "Tasting cups": 8 * a["taste"],
           "Welcome food": 8 * a["gifts"] + 2 * b["gifts"] + fc * 55, "Neighbour thank-you": fc * 120 * 0.62}
    return dict(fa=fa, fb=fb, fc=fc, first=first, cost=cost, kept=kept, cac=cost / first,
                cpr=cost / max(kept, 1e-9), mix=mix, a=a, b=b, c=c)


PLAN = {w: wave_totals(**p) for w, p in WAVES.items()}

# ------------------------------------------------------------------ pilot geography
SECTORS = list(range(102, 114))
TABLE_WEEKS = {104: 1, 110: 1, 106: 2, 108: 2, 103: 3, 109: 3, 111: 4, 113: 4}
DESK_START = {106: 1, 113: 3}
DOOR = {102: (6, 41), 103: (6, 36), 104: (6, 47), 105: (6, 30), 106: (6, 44), 107: (6, 33),
        108: (6, 58), 109: (6, 39), 110: (6, 52), 111: (6, 46), 112: (6, 55), 113: (6, 50)}
FRAMES = list(range(-4, 13)) + [90]


def simulate(w):
    p = WAVES[w]
    a, b, c = unit_plays(**p)
    fc_total = PLAN[w]["fc"]
    weeks = list(range(-4, 13))
    st_ = {s: {"first": 0.0, "kept": 0.0} for s in SECTORS}
    rows, events, cum_spend = [], [], 0.0
    cohort = []                                   # (week, sector, kept)
    ab_cum = {s: 0.0 for s in SECTORS}
    share_w = {}
    # share joins: weeks 3-12, in proportion to A+B first orders already made
    pre = {}
    run = {s: 0.0 for s in SECTORS}
    for wk in range(1, 13):
        pre[wk] = dict(run)
        for s, tw in TABLE_WEEKS.items():
            if tw == wk:
                run[s] += a["first"]
        for s, sw in DESK_START.items():
            if wk >= sw:
                run[s] += b["first"] / (13 - sw)
    weights = {wk: sum(pre[wk].values()) for wk in range(3, 13)}
    tot_w = sum(weights.values())
    for wk in range(3, 13):
        share_w[wk] = fc_total * weights[wk] / tot_w
    for wk in weeks:
        fa = fb = fcw = spend = 0.0
        if wk == -4:
            events.append((wk, "RWA and builder talks: 8 societies, 2 handover projects", "setup"))
        if wk == -3:
            events.append((wk, "Label printers live at the Gurugram hub, packers trained", "setup"))
        if wk == -2:
            events.append((wk, "Money rules live: wallet top-ups shut, refunds to source", "setup"))
            if p["kit"]:
                spend += 8 * a["kit"]
        if wk == -1:
            events.append((wk, "Existing homes get the label on their next order", "setup"))
            spend += 2 * b["print"]
        if wk == 0:
            events.append((wk, "Sunday 'your times' note starts for existing homes", "setup"))
        for s, tw in TABLE_WEEKS.items():
            if tw == wk:
                n = a["first"]
                fa += n
                st_[s]["first"] += n
                ab_cum[s] += n
                cohort.append((wk, s, n * a["ret"]))
                spend += a["staff"] + a["fees"] + a["taste"] + a["gifts"]
                events.append((wk, f"Sector {s} · order-tonight table, 3 evenings · {n:.0f} first orders", "A"))
        for s, sw in DESK_START.items():
            if 1 <= wk and wk >= sw:
                n = b["first"] / (13 - sw)
                fb += n
                st_[s]["first"] += n
                ab_cum[s] += n
                cohort.append((wk, s, n * b["ret"]))
                spend += b["staff"] / (13 - sw) + n * 140
                if wk == sw:
                    events.append((wk, f"Sector {s} · move-in desk opens at the handover office", "B"))
        if wk in share_w:
            fcw = share_w[wk]
            base = sum(pre[wk].values())
            for s in SECTORS:
                part = fcw * pre[wk][s] / base if base else 0
                st_[s]["first"] += part
                cohort.append((wk, s, part * c["ret"]))
            spend += fcw * c["cac"]
            if wk == 3:
                events.append((wk, "Instant shelves open · neighbour share cards go out", "C"))
            else:
                top = max(pre[wk], key=pre[wk].get)
                events.append((wk, f"{fcw:.0f} neighbours join through share cards, most near Sector {top}", "C"))
        if wk == 2:
            events.append((wk, "First read: first orders per 100 flats", "read"))
        if wk == 4:
            events.append((wk, "Read: homes with 3 orders in 21 days", "read"))
        if wk == 6:
            events.append((wk, "Week 6 gate: five numbers against the stop lines", "gate"))
        if wk == 10:
            events.append((wk, "Next location scouted: Golf Course Extension Road", "setup"))
        # kept homes show up once a cohort is 3 weeks old
        for cw, s, k in cohort:
            if cw + 3 == wk:
                st_[s]["kept"] += k
        fd = fa + fb + fcw
        cum_spend += spend
        rows.append(dict(week=wk, A=fa, B=fb, C=fcw, spend=spend, cum_spend=cum_spend,
                         sectors={s: dict(v) for s, v in st_.items()}))
    # day 90: every cohort counted
    final = {s: {"first": st_[s]["first"], "kept": 0.0} for s in SECTORS}
    for cw, s, k in cohort:
        final[s]["kept"] += k
    rows.append(dict(week=90, A=0, B=0, C=0, spend=0, cum_spend=cum_spend, sectors=final))
    events.append((90, "Day 90: homes still ordering are counted as kept", "gate"))
    return rows, events


# ------------------------------------------------------------------ styles
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [data-testid="stAppViewContainer"], .stApp { background:#F4F6FB !important; color:#0B1533 !important;
  font-family:'Plus Jakarta Sans',sans-serif; }
[data-testid="stHeader"] { background:transparent; height:0; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display:none !important; }
.block-container { padding-top:1rem; padding-bottom:2rem; max-width:1380px; }
h1,h2,h3,h4,p,span,label,div { font-family:'Plus Jakarta Sans',sans-serif; }
[data-testid="stWidgetLabel"] p { color:#0B1533 !important; font-weight:700 !important; font-size:.84rem !important; }
div[data-baseweb="select"] > div { background:#fff !important; border-color:#D5DCEA !important; border-radius:12px !important; }
div[data-baseweb="select"] span, div[data-baseweb="select"] div { color:#0B1533 !important; }
ul[role="listbox"], div[data-baseweb="popover"] li { background:#fff !important; color:#0B1533 !important; }
span[data-baseweb="tag"] { background:#E8EDFB !important; border-radius:8px !important; }
span[data-baseweb="tag"] span { color:#2D4DB3 !important; font-weight:700; }
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] { color:#5D6886 !important; font-weight:600; }
[data-testid="stSliderThumbValue"], [data-testid="stThumbValue"] { color:#0B1533 !important; font-weight:800 !important;
  font-family:'Plus Jakarta Sans' !important; }
.stButton > button { background:linear-gradient(135deg,#2D4DB3,#16A6A0); color:#fff !important; border:0;
  border-radius:12px; font-weight:800; padding:.6rem 1.1rem; box-shadow:0 8px 18px rgba(45,77,179,.25);
  transition:transform .15s, box-shadow .15s; width:100%; }
.stButton > button:hover { transform:translateY(-1px); color:#fff !important; box-shadow:0 10px 22px rgba(45,77,179,.32); }
.stButton > button p { color:#fff !important; font-weight:800; }
[class*="st-key-pre_"], [class*="st-key-pre_"] .stButton { width:100% !important; }
[class*="st-key-pre_"] button { width:100% !important; background:#fff; color:#0B1533 !important; border:1.5px solid #D5DCEA; box-shadow:none;
  padding:.45rem .6rem; }
[class*="st-key-pre_"] button p { color:#0B1533 !important; font-weight:700; font-size:.84rem; }
[class*="st-key-pre_"] button:hover { border-color:#2D4DB3; box-shadow:0 4px 12px rgba(45,77,179,.12); }
[data-testid="stTabs"] [role="tablist"] { gap:6px; background:#fff; padding:6px; border-radius:16px;
  box-shadow:0 4px 14px rgba(11,21,51,.06); width:fit-content; border:1px solid #E3E8F2; }
[data-testid="stTab"] { border-radius:12px !important; padding:10px 26px !important; background:transparent; height:auto !important; }
[data-testid="stTab"] p { font-weight:800 !important; color:#5D6886 !important; font-size:1rem !important; }
[data-testid="stTab"][aria-selected="true"] { background:linear-gradient(135deg,#0B1533,#2D4DB3) !important; }
[data-testid="stTab"][aria-selected="true"] p { color:#fff !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"],
[data-testid="stTabs"] .react-aria-SelectionIndicator { display:none !important; }
[data-testid="stTabs"] [role="tablist"] + div, [data-testid="stTabs"] hr { border:0 !important; }
[data-testid="stMultiSelect"] [data-tag] { background:#2D4DB3 !important; color:#fff !important; border-radius:8px !important; }
[data-testid="stMultiSelect"] [data-tag] span, [data-testid="stMultiSelect"] [data-tag] button { color:#fff !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius:20px !important; }
[class*="st-key-card_"] { background:#fff; border:1px solid #E3E8F2; border-radius:20px;
  box-shadow:0 8px 24px rgba(11,21,51,.06); padding:16px 18px 14px; }
[data-testid="stSegmentedControl"] button, [data-testid="stButtonGroup"] button { border-radius:10px !important; }
[data-testid="stButtonGroup"] button p { font-weight:700 !important; }
[data-testid="stExpander"] details { background:#fff; border-radius:14px; border:1px solid #E3E8F2; }
[data-testid="stExpander"] summary p { font-weight:700; color:#0B1533 !important; }

.top { position:relative; overflow:hidden; border-radius:22px; padding:20px 26px; margin-bottom:14px; color:#fff;
  background:linear-gradient(100deg,#0B1533 0%,#172A6B 42%,#3A3F8F 66%,#B9667A 86%,#F2A23A 100%);
  box-shadow:0 14px 34px rgba(11,21,51,.25); display:flex; align-items:center; justify-content:space-between; }
.top:before { content:''; position:absolute; inset:0; background-image:
  radial-gradient(1.4px 1.4px at 8% 30%, #fff 50%, transparent 51%), radial-gradient(1px 1px at 18% 70%, #fff 50%, transparent 51%),
  radial-gradient(1.2px 1.2px at 27% 22%, #fff 50%, transparent 51%), radial-gradient(1px 1px at 36% 60%, #fff 50%, transparent 51%),
  radial-gradient(1.4px 1.4px at 45% 35%, #fff 50%, transparent 51%), radial-gradient(1px 1px at 53% 78%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 12% 85%, #fff 50%, transparent 51%), radial-gradient(1.2px 1.2px at 60% 18%, #fff 50%, transparent 51%);
  opacity:.75; }
.top > * { position:relative; }
.brand { display:flex; align-items:center; gap:16px; }
.mark { width:54px; height:54px; border-radius:16px; background:#fff; display:flex; align-items:center; justify-content:center;
  font-weight:800; font-size:1.6rem; color:#2D4DB3; box-shadow:0 6px 16px rgba(0,0,0,.2); position:relative; }
.mark:after { content:''; position:absolute; right:9px; top:9px; width:9px; height:9px; border-radius:50%; background:#F2A23A; }
.brand h1 { color:#fff !important; margin:0; font-size:1.75rem; line-height:1.1; padding:0; font-weight:800; letter-spacing:-.01em; }
.brand small { color:#C9D3F5; font-size:.9rem; font-weight:500; }
.chips { display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; max-width:560px; }
.chip { background:rgba(255,255,255,.13); border:1px solid rgba(255,255,255,.3); color:#fff; padding:7px 13px;
  border-radius:999px; font-size:.8rem; font-weight:700; backdrop-filter:blur(4px); white-space:nowrap; }
.chip.live { background:rgba(11,21,51,.35); }
.dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#6EF0B9; margin-right:7px; animation:pulse 1.4s infinite; }
@keyframes pulse { 0%{opacity:1} 50%{opacity:.25} 100%{opacity:1} }

.h { font-weight:800; color:#0B1533; font-size:1.04rem; margin:0 0 2px; letter-spacing:-.01em; }
.sub { color:#5D6886; font-size:.84rem; margin:0 0 10px; }
.eyebrow { font-weight:800; font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:#16A6A0; }

/* night timeline */
.sky { position:relative; height:150px; border-radius:16px; overflow:hidden;
  background:linear-gradient(90deg,#33508F 0%,#1B2A5C 18%,#0B1533 40%,#0B1533 55%,#2B2C6E 70%,#9A5C83 84%,#F2A23A 94%,#FBD38A 100%); }
.sky .star { position:absolute; width:2px; height:2px; background:#fff; border-radius:50%; opacity:.7; }
.sky .moon { position:absolute; top:14px; width:22px; height:22px; border-radius:50%; box-shadow:-6px 3px 0 0 #F6E7B8; }
.sky .sun { position:absolute; bottom:-16px; width:44px; height:44px; border-radius:50%; background:#FFD47A;
  box-shadow:0 0 30px 8px rgba(255,212,122,.7); }
.sky .tick { position:absolute; bottom:6px; color:rgba(255,255,255,.75); font-size:.7rem; font-weight:700; transform:translateX(-50%); }
.sky .cut { position:absolute; top:0; bottom:0; border-left:2px dashed rgba(255,255,255,.55); }
.sky .cutl { position:absolute; top:8px; color:#fff; font-size:.68rem; font-weight:800; letter-spacing:.08em;
  background:rgba(255,255,255,.14); padding:2px 7px; border-radius:6px; transform:translateX(6px); }
.pin { position:absolute; top:46px; transform:translateX(-50%); text-align:center; }
.pin .b { width:16px; height:16px; border-radius:50%; margin:0 auto; border:3px solid #fff; box-shadow:0 0 0 4px rgba(255,255,255,.18); }
.pin .t { margin-top:6px; color:#fff; font-family:'JetBrains Mono',monospace; font-weight:700; font-size:.8rem; white-space:nowrap; }
.pin .n { color:rgba(255,255,255,.8); font-size:.68rem; font-weight:700; white-space:nowrap; }
.pin.on .b { animation:ring 1.6s infinite; }
.pin.up { top:6px; }
@keyframes ring { 0%{box-shadow:0 0 0 0 rgba(255,255,255,.55)} 100%{box-shadow:0 0 0 14px rgba(255,255,255,0)} }
.flow { position:absolute; top:53px; height:3px; background:linear-gradient(90deg,#fff,#F2A23A); opacity:.85; border-radius:3px; }
.lane { position:relative; height:46px; margin-top:8px; border-radius:12px; background:#F1F3F8; overflow:hidden; }
.lane .unk { position:absolute; top:8px; bottom:8px; left:0; border-radius:8px;
  background:repeating-linear-gradient(45deg,#C9D0DF 0 6px,#DDE2EC 6px 12px); }
.lane .lt { position:absolute; left:12px; top:13px; font-size:.78rem; font-weight:800; color:#5D6886; }
.lane .q { position:absolute; top:9px; transform:translateX(-50%); width:28px; height:28px; border-radius:50%; background:#5D6886;
  color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; font-size:.8rem; }
.lane .qd { position:absolute; top:15px; width:12px; height:12px; border-radius:50%; background:#0B1533; transform:translateX(-50%); }
.lane .ql { position:absolute; top:13px; font-size:.75rem; font-weight:700; color:#0B1533; }

.steps { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin-top:12px; }
.stp { border:1px solid #E3E8F2; border-radius:14px; padding:10px 12px; background:#FBFCFE; position:relative; }
.stp .k { font-size:.7rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; color:var(--c); }
.stp .v { font-family:'JetBrains Mono',monospace; font-weight:700; font-size:1.05rem; color:#0B1533; margin-top:2px; }
.stp .d { font-size:.76rem; color:#5D6886; margin-top:2px; }
.stp.miss { background:#FDF1F1; border-color:#F3C4C4; }
.stp.miss .v { text-decoration:line-through; color:#D64545; }

.nums { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:10px; }
.num { border-radius:14px; padding:12px 14px; background:linear-gradient(135deg,#F5F7FD,#EEF2FB); }
.num .v { font-weight:800; font-size:1.45rem; color:#0B1533; line-height:1.1; }
.num .l { font-size:.76rem; color:#5D6886; font-weight:600; margin-top:3px; }
.num.dark { background:linear-gradient(135deg,#0B1533,#2D4DB3); }
.num.dark .v, .num.dark .l { color:#fff; }

/* kraft bag + thermal label */
.bag { position:relative; border-radius:6px 6px 16px 16px; padding:34px 18px 20px; margin-top:4px;
  background:repeating-linear-gradient(90deg,rgba(0,0,0,.025) 0 2px,transparent 2px 7px),
  linear-gradient(160deg,#D9B98A,#C9A06B 55%,#B98F5C); box-shadow:inset 0 -10px 22px rgba(0,0,0,.12), 0 14px 26px rgba(11,21,51,.16); }
.bag:before { content:''; position:absolute; left:0; right:0; top:0; height:14px;
  background:linear-gradient(-45deg,#F4F6FB 7px,transparent 0) 0 0/14px 14px, linear-gradient(45deg,#F4F6FB 7px,transparent 0) 0 0/14px 14px; }
.bag .fold { position:absolute; left:0; right:0; top:14px; height:10px; background:rgba(0,0,0,.08); }
.lbl { background:#FFFEFA; border-radius:4px; padding:14px 16px 12px; font-family:'JetBrains Mono',monospace; color:#111;
  box-shadow:0 2px 0 rgba(0,0,0,.06), 0 6px 14px rgba(0,0,0,.18); transform:rotate(-1.2deg); position:relative; }
.lbl .hd { display:flex; justify-content:space-between; align-items:baseline; border-bottom:2px solid #111; padding-bottom:6px; }
.lbl .wm { font-family:'Plus Jakarta Sans'; font-weight:800; font-size:1.15rem; letter-spacing:-.02em; }
.lbl .tag { font-size:.66rem; font-weight:700; border:1.5px solid #111; padding:1px 6px; border-radius:4px; }
.lbl .it { font-size:1.05rem; font-weight:700; margin:8px 0 4px; font-family:'Plus Jakarta Sans'; }
.lbl .row { display:flex; justify-content:space-between; font-size:.8rem; padding:4px 0; border-bottom:1px dashed #BBB; }
.lbl .row b { font-weight:700; }
.lbl .row.hl { background:#FFF3DA; margin:0 -6px; padding:4px 6px; }
.lbl .ing { font-size:.68rem; margin-top:6px; color:#333; }
.lbl .bc { height:30px; margin-top:8px; background:repeating-linear-gradient(90deg,#111 0 2px,transparent 2px 4px,#111 4px 5px,transparent 5px 8px,#111 8px 11px,transparent 11px 12px); }
.lbl .bcn { font-size:.62rem; text-align:center; letter-spacing:.2em; margin-top:2px; }
.lbl .stamp { position:absolute; left:50%; top:80%; transform:translate(-50%,-50%) rotate(-10deg); white-space:nowrap; box-shadow:0 4px 12px rgba(214,69,69,.18); border:3px solid #D64545; color:#D64545;
  font-family:'Plus Jakarta Sans'; font-weight:800; font-size:.92rem; padding:4px 10px; border-radius:8px; background:rgba(255,255,255,.85); letter-spacing:.06em; }
.qc { margin-top:12px; border-radius:12px; background:#ECEFF5; padding:10px 12px; font-family:'JetBrains Mono',monospace; font-size:.74rem; color:#5D6886; }
.qc .row { display:flex; justify-content:space-between; padding:2px 0; }
.qc b { color:#0B1533; }

/* phone */
.phone { width:100%; max-width:300px; margin:0 auto; border-radius:34px; background:#0B1533; padding:10px; box-shadow:0 18px 40px rgba(11,21,51,.28); }
.screen { border-radius:26px; overflow:hidden; background:#EFE7DC; }
.ph { background:#0F5C55; color:#fff; padding:12px 14px 10px; display:flex; align-items:center; gap:10px; }
.ph .av { width:32px; height:32px; border-radius:50%; background:#fff; color:#2D4DB3; font-weight:800; display:flex; align-items:center; justify-content:center; }
.ph .nm { font-weight:800; font-size:.86rem; }
.ph .st { font-size:.68rem; opacity:.8; }
.chat { padding:12px 10px 14px; min-height:360px; display:flex; flex-direction:column; gap:8px;
  background-image:radial-gradient(rgba(0,0,0,.035) 1px, transparent 1px); background-size:12px 12px; }
.bub { background:#fff; border-radius:4px 14px 14px 14px; padding:9px 11px 6px; font-size:.79rem; color:#111; max-width:92%;
  box-shadow:0 1px 1px rgba(0,0,0,.08); line-height:1.35; animation:pop .5s ease-out; }
.bub.me { align-self:flex-end; background:#D9FDD3; border-radius:14px 4px 14px 14px; }
.bub .tm { text-align:right; font-size:.62rem; color:#888; margin-top:3px; }
.bub b { font-weight:800; }
.bub.alert { border-left:4px solid #D64545; }
.bub.ok { border-left:4px solid #22A06B; }
.daysep { align-self:center; background:#E1F0FA; color:#4B5B76; font-size:.64rem; font-weight:700; padding:3px 9px; border-radius:7px; }
@keyframes pop { from{transform:translateY(6px); opacity:0} to{transform:none; opacity:1} }

/* map */
.mapwrap { border-radius:18px; overflow:hidden; border:1px solid #E3E8F2; background:#F7F9FD; }
.kpis { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.kpi { background:#fff; border:1px solid #E3E8F2; border-radius:16px; padding:12px 14px; position:relative; overflow:hidden; }
.kpi:before { content:''; position:absolute; left:0; top:0; bottom:0; width:0; }
.kpi .v { font-weight:800; font-size:1.6rem; color:#0B1533; line-height:1.1; }
.kpi .v small { font-size:.85rem; color:#5D6886; font-weight:700; }
.kpi .l { font-size:.76rem; color:#5D6886; font-weight:600; margin-top:2px; }
.kpi.wide { grid-column:span 2; background:linear-gradient(120deg,#0B1533,#2D4DB3); border:0; }
.kpi.wide .v, .kpi.wide .l, .kpi.wide .v small { color:#fff; }
.meter { height:10px; background:rgba(255,255,255,.2); border-radius:99px; margin-top:9px; position:relative; }
.meter span { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#6EF0B9,#16A6A0); }
.meter i { position:absolute; top:-4px; height:18px; width:2px; background:#F2A23A; }
.wk { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; }
.wk .big { font-weight:800; font-size:1.25rem; color:#0B1533; }
.wk .ph2 { font-size:.72rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; padding:5px 10px; border-radius:999px; }
.feed { margin-top:10px; max-height:236px; overflow:hidden; }
.ev { display:flex; gap:10px; align-items:flex-start; padding:7px 0; border-bottom:1px dashed #E3E8F2; font-size:.82rem; color:#0B1533; }
.ev .w { font-weight:800; font-size:.7rem; min-width:46px; color:#fff; border-radius:6px; padding:2px 6px; text-align:center; margin-top:1px; }
.ev.new { animation:flash 1.3s ease-out; }
@keyframes flash { from { background:#FFF3DA; } to { background:transparent; } }

/* gate */
.verdict { border-radius:20px; padding:18px 22px; color:#fff; display:flex; gap:20px; align-items:center; position:relative; overflow:hidden; }
.verdict .stamp2 { font-weight:800; font-size:2.1rem; letter-spacing:.06em; border:3px solid rgba(255,255,255,.85); border-radius:14px;
  padding:6px 18px; transform:rotate(-3deg); white-space:nowrap; }
.verdict .big { font-weight:800; font-size:1.15rem; line-height:1.3; }
.verdict .sm { font-size:.86rem; opacity:.9; margin-top:3px; }
.bul { display:grid; grid-template-columns:200px 1fr 92px; gap:12px; align-items:center; padding:9px 0; border-bottom:1px dashed #E3E8F2; }
.bul .n { font-size:.84rem; font-weight:700; color:#0B1533; }
.bul .n small { display:block; color:#5D6886; font-weight:600; font-size:.72rem; }
.bar { position:relative; height:16px; border-radius:99px; overflow:visible; display:flex; }
.bar span { height:100%; display:block; }
.bar span:first-child { border-radius:99px 0 0 99px; }
.bar span:last-child { border-radius:0 99px 99px 0; }
.bar .mk { position:absolute; top:-6px; width:6px; height:28px; border-radius:4px; background:#0B1533; transform:translateX(-50%);
  box-shadow:0 0 0 2px #fff; transition:left .4s; }
.bar .pl { position:absolute; top:-3px; width:2px; height:22px; background:#5D6886; opacity:.7; transform:translateX(-50%); }
.bul .s { font-weight:800; font-size:.86rem; text-align:right; }
.bul .s:before { content:''; display:inline-block; width:10px; height:10px; border-radius:50%; background:var(--c); margin-right:6px; }
.money { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:12px 0 4px; }
.mo { border-radius:16px; padding:12px 14px; border:1px solid #E3E8F2; background:#fff; }
.mo .v { font-weight:800; font-size:1.45rem; color:#0B1533; line-height:1.1; }
.mo .l { font-size:.75rem; color:#5D6886; font-weight:600; margin-top:3px; }
.mo.hero { background:linear-gradient(135deg,#0B1533,#2D4DB3); border:0; }
.mo.hero .v, .mo.hero .l { color:#fff; }
.next { margin-top:10px; border-radius:14px; padding:11px 14px; background:#F5F7FD; font-size:.84rem; color:#0B1533; display:flex; gap:10px; align-items:center; }
.next b { font-weight:800; }
.plays { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:12px; }
.play { border-radius:14px; padding:11px 13px; background:#FBFCFE; border:1px solid #E3E8F2; border-top:4px solid var(--c); }
.play .pt { font-weight:800; font-size:.86rem; color:#0B1533; }
.play .pd { font-size:.74rem; color:#5D6886; margin-top:3px; line-height:1.35; min-height:40px; }
.play .pn { display:flex; gap:14px; margin-top:7px; font-size:.76rem; color:#5D6886; }
.play .pn b { color:#0B1533; font-size:.95rem; font-weight:800; }
.rules { margin-top:14px; background:#fff; border:1px solid #E3E8F2; border-radius:18px; padding:12px 14px; box-shadow:0 8px 24px rgba(11,21,51,.06); }
.rules .r { display:flex; gap:10px; align-items:center; padding:6px 0; border-bottom:1px dashed #E3E8F2; font-size:.8rem; color:#0B1533; }
.rules .r:last-child { border-bottom:0; }
.rules .ic { width:26px; height:26px; border-radius:8px; background:#EEF2FB; color:#2D4DB3; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:.8rem; flex:none; }
.legend { display:flex; gap:16px; flex-wrap:wrap; margin-top:8px; font-size:.76rem; color:#5D6886; font-weight:600; }
.legend i { display:inline-block; width:11px; height:11px; border-radius:50%; margin-right:6px; vertical-align:-1px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def H(html):
    st.markdown("".join(line.strip() for line in html.split("\n")), unsafe_allow_html=True)


def fmt_inr(x):
    x = round(x)
    s = str(abs(int(x)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if x < 0 else "") + "₹" + s


def lakh(x):
    return f"₹{x / 1e5:.2f} L"


# ------------------------------------------------------------------ header
now = datetime.now(IST)
cut = now.replace(hour=23, minute=59, second=0, microsecond=0)
if now.hour < 6:
    clock_chip = f"<span class='chip live'><span class='dot'></span>Buying run on · {now:%I:%M %p}</span>"
elif now < cut:
    mins = int((cut - now).total_seconds() // 60)
    clock_chip = f"<span class='chip live'><span class='dot'></span>Tonight's cut-off in {mins // 60} h {mins % 60:02d} m</span>"
else:
    clock_chip = "<span class='chip live'><span class='dot'></span>Cut-off passed · buying starts 3 AM</span>"

H(f"""
<div class='top'>
  <div class='brand'><div class='mark'>h</div>
    <div><h1>Handpickd Pilot Desk</h1><small>Bought or made after you order · both times on every pack</small></div></div>
  <div class='chips'>{clock_chip}
    <span class='chip'>Dwarka Expressway · Sectors 102–113</span>
    <span class='chip'>Overnight first · Instant from week 3</span>
    <span class='chip'>Team ARTHA · Case Union 4.0</span></div>
</div>
""")

tab1, tab2, tab3 = st.tabs(["Your order", "Pilot map", "Week 6 gate"])

# ================================================================== TAB 1
ITEMS = {
    "Set dahi · 400 g": dict(kind="made", step="Milk set to dahi", at=(0, 40), qty=400, price=56, pack=(5, 5), w=402,
                             ing="Milk, curd culture", line="Made after you order"),
    "Paneer · 200 g": dict(kind="made", step="Milk set to paneer", at=(1, 15), qty=200, price=95, pack=(5, 9), w=203,
                           ing="Milk, lemon juice", line="Made after you order"),
    "Atta · 5 kg": dict(kind="made", step="Wheat milled to atta", at=(1, 50), qty=5000, price=265, pack=(4, 40), w=5020,
                        ing="Whole wheat", line="Milled after you order"),
    "Tomato · 1 kg": dict(kind="bought", step="Bought on the 3 AM run", at=(3, 40), qty=1000, price=48, pack=(4, 58), w=1012,
                          ing="Ripeness you picked: for today", line="Bought after you order"),
    "Bhindi · 500 g": dict(kind="bought", step="Bought on the 3 AM run", at=(3, 25), qty=500, price=46, pack=(4, 52), w=506,
                           ing="Ripeness you picked: tender", line="Bought after you order"),
    "Onion · 2 kg": dict(kind="bought", step="Bought on the 3 AM run", at=(3, 30), qty=2000, price=70, pack=(4, 49), w=2016,
                         ing="Ripeness you picked: dry, for storing", line="Bought after you order"),
    "Coriander · 100 g": dict(kind="bought", step="Bought on the 3 AM run", at=(3, 50), qty=100, price=15, pack=(5, 11), w=104,
                              ing="Ripeness you picked: for today", line="Bought after you order"),
}


def wtxt(g):
    return f"{g / 1000:.2f} kg".replace(".00 kg", " kg") if g >= 1000 else f"{g:.0f} g"


def tlabel(dt):
    return dt.strftime("%I:%M %p").lstrip("0")


with tab1:
    with st.container(key="card_a"):
        c1, c2, c3, c4 = st.columns([1.4, 1.1, 0.5, 1.65])
        basket = c1.multiselect("Tonight's basket", list(ITEMS), default=["Tomato · 1 kg", "Set dahi · 400 g", "Atta · 5 kg",
                                                                         "Bhindi · 500 g"], key="basket")
        if not basket:
            basket = ["Set dahi · 400 g"]
        times = [f"{h:02d}:{m:02d}" for h in range(18, 24) for m in range(0, 60)]
        otime = c2.select_slider("You order at", options=times, value="22:12",
                                 format_func=lambda t: datetime.strptime(t, "%H:%M").strftime("%I:%M %p").lstrip("0"))
        sector = c3.selectbox("Sector", SECTORS, index=SECTORS.index(108))
        morning = c4.segmented_control("Tomorrow morning", ["All good", "Item skipped", "Short weight"], default="All good",
                                       key="morning") or "All good"

    d1, d2, d3 = st.columns([2.05, 1.25, 1.05], gap="medium")
    with d2:
        card_c = st.container(key="card_c")
        card_c.markdown("<div class='eyebrow'>The after-order label</div><div class='h' style='margin-bottom:6px'>Printed on every pack</div>",
                        unsafe_allow_html=True)
        pick = card_c.selectbox("Show the label on", basket, label_visibility="collapsed",
                                index=basket.index("Set dahi · 400 g") if "Set dahi · 400 g" in basket else 0)
    it = ITEMS[pick]
    day0 = now.date() if now.hour >= 6 else (now - timedelta(days=1)).date()
    oh, om = map(int, otime.split(":"))
    t_order = datetime(day0.year, day0.month, day0.day, oh, om)
    nxt = t_order.replace(hour=0, minute=0) + timedelta(days=1)
    t_make = nxt + timedelta(hours=it["at"][0], minutes=it["at"][1])
    t_pack = nxt + timedelta(hours=it["pack"][0], minutes=it["pack"][1])
    t_door = nxt + timedelta(hours=DOOR[sector][0], minutes=DOOR[sector][1])
    skipped = morning == "Item skipped"
    short = morning == "Short weight"
    w_print = round(it["qty"] * 0.93) if short else it["w"]
    refund = it["price"] if skipped else (-(-it["price"] * (it["qty"] - w_print) // it["qty"]) if short else 0)
    paid = sum(ITEMS[b]["price"] for b in basket)
    short_name = pick.split(" · ")[0]

    # ---- night timeline (6 PM to 8 AM)
    T0 = t_order.replace(hour=18, minute=0)
    span = 14 * 60

    def pos(t):
        return max(0.0, min(100.0, (t - T0).total_seconds() / 60 / span * 100))

    p_o, p_m, p_p, p_d, p_c = pos(t_order), pos(t_make), pos(t_pack), pos(t_door), pos(nxt - timedelta(minutes=1))
    stars = "".join(f"<span class='star' style='left:{x}%;top:{y}px'></span>" for x, y in
                    [(22, 22), (31, 70), (38, 18), (44, 96), (49, 40), (56, 80), (61, 24), (34, 44), (27, 104), (52, 112)])
    ticks = "".join(f"<span class='tick' style='left:{pos(T0 + timedelta(hours=h))}%'>{lbl}</span>" for h, lbl in
                    [(0, ""), (2, "8 PM"), (4, "10 PM"), (6, "12 AM"), (8, "2 AM"), (10, "4 AM"), (12, "6 AM")])
    mk_col = RED if skipped else SAFFRON
    pins = (f"<div class='pin' style='left:{p_o}%'><div class='b' style='background:#fff'></div><div class='t'>{tlabel(t_order)}</div><div class='n'>You order</div></div>"
            f"<div class='pin on' style='left:{p_m}%'><div class='b' style='background:{mk_col}'></div><div class='t'>{tlabel(t_make)}</div>"
            f"<div class='n'>{'Not bought' if skipped else ('Made' if it['kind'] == 'made' else 'Bought')}</div></div>"
            f"<div class='pin up' style='left:{p_p}%'><div class='n'>Packed</div><div class='t' style='margin:0 0 6px'>{tlabel(t_pack)}</div><div class='b' style='background:{TEAL}'></div></div>"
            f"<div class='pin' style='left:{p_d}%'><div class='b' style='background:{LEAF}'></div><div class='t'>{tlabel(t_door)}</div><div class='n'>At door</div></div>")
    flow = f"<div class='flow' style='left:{p_o}%;width:{p_d - p_o}%'></div>"
    q_door = pos(t_order + timedelta(minutes=10))
    gap_h = (t_make - t_order).total_seconds() / 3600
    door_h = (t_door - t_make).total_seconds() / 3600

    with d1:
        with st.container(key="card_b"):
            H(f"""
            <div class='eyebrow'>Where your order sits on the food's clock</div>
            <div class='h'>{short_name}: every step happens after you tap order</div>
            <div class='sub'>Handpickd holds no stock, so the buy or make time always sits to the right of your order.</div>
            <div class='sky'>{stars}<span class='moon' style='left:{p_c - 1.5}%'></span><span class='sun' style='left:calc({pos(nxt + timedelta(hours=6, minutes=20))}% - 22px)'></span>
              <span class='cut' style='left:{p_c}%'></span><span class='cutl' style='left:{p_c}%'>CUT-OFF 11:59 PM</span>
              {flow}{pins}{ticks}</div>
            <div style='display:flex;justify-content:space-between;margin-top:10px;font-size:.76rem;font-weight:800;color:#5D6886'>
              <span>SAME ITEM FROM A DARK STORE</span><span>stock time not on the pack</span></div>
            <div class='lane' style='margin-top:4px'><div class='unk' style='left:0;width:{p_o}%'></div>
              <span class='lt' style='color:#0B1533'>stocked: ?</span>
              <span class='qd' style='left:{p_o}%'></span>
              <span class='q' style='left:{q_door}%;background:{GREY};color:#0B1533'>⚡</span>
              <span class='ql' style='left:calc({q_door}% + 20px)'>at door {tlabel(t_order + timedelta(minutes=10))} · buy time unknown</span></div>
            """)
            stp_m = "miss" if skipped else ""
            H(f"""
            <div class='steps'>
              <div class='stp' style='--c:{INDIGO}'><div class='k'>You ordered</div><div class='v'>{tlabel(t_order)}</div><div class='d'>{t_order:%a} · Sector {sector}</div></div>
              <div class='stp {stp_m}' style='--c:{SAFFRON}'><div class='k'>{'Made' if it['kind'] == 'made' else 'Bought'}</div><div class='v'>{tlabel(t_make)}</div><div class='d'>{'Skipped, refund sent' if skipped else it['step']}</div></div>
              <div class='stp' style='--c:{TEAL}'><div class='k'>Weighed, packed</div><div class='v'>{tlabel(t_pack)}</div><div class='d'>{'Not in bag' if skipped else wtxt(w_print) + ' printed'}</div></div>
              <div class='stp' style='--c:{LEAF}'><div class='k'>At your door</div><div class='v'>{tlabel(t_door)}</div><div class='d'>{t_door:%a} · rider for {sector}</div></div>
            </div>
            <div class='nums'>
              <div class='num dark'><div class='v'>0 min</div><div class='l'>your {short_name.lower()} waited on a shelf before you ordered</div></div>
              <div class='num'><div class='v'>{int(gap_h)} h {int(round(gap_h % 1 * 60)):02d} m</div><div class='l'>after your order, it was {'made' if it['kind'] == 'made' else 'bought'}</div></div>
              <div class='num'><div class='v'>{int(door_h)} h {int(round(door_h % 1 * 60)):02d} m</div><div class='l'>from {'kitchen' if it['kind'] == 'made' else 'purchase'} to your door</div></div>
            </div>
            """)

    with d2:
        with card_c:
            stamp = f"<div class='stamp'>SKIPPED · ₹{refund} REFUNDED</div>" if skipped else (
                f"<div class='stamp'>UNDER 95% · ₹{refund} BACK</div>" if short else "")
            wrow = (f"<div class='row'><span>Weighed and packed</span><b>{t_pack:%a} {tlabel(t_pack)}</b></div>"
                    f"<div class='row hl'><span>Printed weight</span><b>{wtxt(w_print)} of {wtxt(it['qty'])}</b></div>") if not skipped else (
                    "<div class='row'><span>Weighed and packed</span><b>not packed</b></div>"
                    "<div class='row hl'><span>Printed weight</span><b>—</b></div>")
            H(f"""
            <div class='bag'><div class='fold'></div>
              <div class='lbl' style='{"opacity:.93;filter:grayscale(.35)" if skipped else ""}'>
                <div class='hd'><span class='wm'>handpickd</span><span class='tag'>SECTOR {sector}</span></div>
                <div class='it'>{pick}</div><div style='font-size:.7rem;font-weight:700;letter-spacing:.06em;margin-bottom:4px'>{it['line'].upper()}</div>
                <div class='row'><span>You ordered</span><b>{t_order:%a} {tlabel(t_order)}</b></div>
                <div class='row'><span>{it['step']}</span><b>{t_make:%a} {tlabel(t_make)}</b></div>
                {wrow}
                <div class='row'><span>At your door</span><b>{t_door:%a} {tlabel(t_door)}</b></div>
                <div class='ing'>{it['ing']} · one price for the sector ₹{it['price']}</div>
                <div class='bc'></div><div class='bcn'>HP {sector} {t_order:%d%m} {oh:02d}{om:02d} {abs(hash(pick)) % 9000 + 1000}</div>
                {stamp}
              </div>
            </div>
            <div class='qc'><div style='font-weight:700;color:#0B1533;margin-bottom:4px;font-family:Plus Jakarta Sans'>Same {short_name.lower()}, from a dark store</div>
              <div class='row'><span>Ordered</span><b>{tlabel(t_order)}</b></div>
              <div class='row'><span>Bought or made</span><b>not shown</b></div>
              <div class='row'><span>At door</span><b>{tlabel(t_order + timedelta(minutes=10))}</b></div></div>
            """)

    with d3:
        if skipped:
            why = (f"the {short_name.lower()} we found on the 3 AM run was not good enough, so we did not buy it"
                   if it["kind"] == "bought" else f"the batch for your {short_name.lower()} failed our kitchen check, so we did not send it")
            m3 = (f"<div class='bub alert'>Good morning. {why[0].upper() + why[1:]}.<br><b>₹{refund} is back in your UPI</b> at 6:04 AM. "
                  f"Ref ends 7719.<br>The rest of your bag reaches by {tlabel(t_door)}. Want {short_name.lower()} tomorrow? Reply 1."
                  f"<div class='tm'>6:04 AM</div></div><div class='bub me'>1<div class='tm'>6:09 AM ✓✓</div></div>"
                  f"<div class='bub'>Added to tonight's list.<div class='tm'>6:09 AM</div></div>")
        elif short:
            m3 = (f"<div class='bub alert'>Your {short_name.lower()} was packed at <b>{wtxt(w_print)}</b>, under 95% of the "
                  f"{wtxt(it['qty'])} you ordered.<br><b>₹{refund} is back in your UPI</b>. No ticket needed.<div class='tm'>{tlabel(t_pack + timedelta(minutes=3))}</div></div>")
        else:
            m3 = (f"<div class='bub ok'>At your door {tlabel(t_door)}. Every pack carries its order and "
                  f"{'make' if it['kind'] == 'made' else 'buy'} time. Nothing was skipped.<div class='tm'>{tlabel(t_door + timedelta(minutes=1))}</div></div>")
        items_html = " · ".join(f"{b.split(' · ')[0]} {b.split(' · ')[1]}" for b in basket)
        H(f"""
        <div class='phone'><div class='screen'>
          <div class='ph'><div class='av'>h</div><div><div class='nm'>Handpickd · Sector {sector}</div><div class='st'>replies within 2 hours, 7 AM to 10 PM</div></div></div>
          <div class='chat'>
            <span class='daysep'>{t_order:%a %d %b}</span>
            <div class='bub'><b>Order placed · {tlabel(t_order)}</b><br>{items_html}<br>Bought and made after midnight, at your door by 7 AM.<br>
              <b>Paid ₹{paid} by UPI · no wallet</b><div class='tm'>{tlabel(t_order)}</div></div>
            <span class='daysep'>{t_door:%a %d %b}</span>
            {m3}
          </div></div></div>
        <div class='rules'><div class='eyebrow' style='margin-bottom:4px'>Money rules on this order</div>
          <div class='r'><span class='ic'>₹</span>Paid per order by UPI, no wallet top-up</div>
          <div class='r'><span class='ic'>↺</span>Skipped item refunded to source by 6:15 AM</div>
          <div class='r'><span class='ic'>⚖</span>Under 95% of ordered weight refunded, no ticket</div>
          <div class='r'><span class='ic'>=</span>One price list for Sector {sector}, same on every phone</div></div>
        """)

# ================================================================== TAB 2
TABLE_SET, DESK_SET = set(TABLE_WEEKS), set(DESK_START)


def road_y(x):
    return 178 + (x - 10) * 0.105


def sector_svg(frame, wk):
    W_, H_ = 900, 400
    parts = [f"<svg viewBox='0 0 {W_} {H_}' width='100%' xmlns='http://www.w3.org/2000/svg' style='display:block'>",
             "<defs><pattern id='g' width='22' height='22' patternUnits='userSpaceOnUse'><path d='M22 0H0V22' fill='none' stroke='#E9EDF5' stroke-width='1'/></pattern>"
             "<filter id='sh' x='-10%' y='-10%' width='120%' height='130%'><feDropShadow dx='0' dy='3' stdDeviation='4' flood-color='#0B1533' flood-opacity='.10'/></filter></defs>",
             f"<rect width='{W_}' height='{H_}' fill='url(#g)'/>"]
    # expressway
    x0, x1 = -10, 910
    parts.append(f"<polygon points='{x0},{road_y(x0) - 19} {x1},{road_y(x1) - 19} {x1},{road_y(x1) + 19} {x0},{road_y(x0) + 19}' fill='#EADCC2'/>")
    parts.append(f"<line x1='{x0}' y1='{road_y(x0)}' x2='{x1}' y2='{road_y(x1)}' stroke='#fff' stroke-width='2.5' stroke-dasharray='14 10'/>")
    parts.append(f"<text x='8' y='{road_y(8) - 5}' font-size='10.5' font-weight='800' fill='#9A8A6A' transform='rotate(6 8 {road_y(8)})'>◂ DWARKA, DELHI</text>")
    parts.append(f"<text x='893' y='{road_y(893) - 5}' text-anchor='end' font-size='10.5' font-weight='800' fill='#9A8A6A' transform='rotate(6 893 {road_y(893)})'>NH-48 ▸</text>")
    # hub + instant ring
    hx, hy = 382, road_y(382)
    if wk >= 3:
        parts.append(f"<circle cx='{hx}' cy='{hy}' r='150' fill='rgba(22,166,160,.06)' stroke='{TEAL}' stroke-width='1.6' stroke-dasharray='6 6'/>")
        parts.append(f"<text x='{hx}' y='{hy - 158}' text-anchor='middle' font-size='11' font-weight='800' fill='{TEAL}'>INSTANT · 3 KM</text>")
    parts.append(f"<rect x='{hx - 17}' y='{hy - 17}' width='34' height='34' rx='9' fill='{NIGHT}' filter='url(#sh)'/>"
                 f"<path d='M{hx - 9} {hy + 8}V{hy - 3}L{hx} {hy - 10}L{hx + 9} {hy - 3}V{hy + 8}Z' fill='none' stroke='#fff' stroke-width='2'/>"
                 f"<line x1='{hx - 5}' y1='{hy + 1}' x2='{hx + 5}' y2='{hy + 1}' stroke='#fff' stroke-width='2'/><line x1='{hx - 5}' y1='{hy + 5}' x2='{hx + 5}' y2='{hy + 5}' stroke='#fff' stroke-width='2'/>")
    bw, bh = 128, 96
    for i, s in enumerate(SECTORS):
        col, above = i // 2, (s % 2 == 0)
        bx = 18 + col * 147 + (0 if above else 14)
        cy = road_y(bx + bw / 2)
        by = cy - 30 - bh if above else cy + 30
        data = frame["sectors"][s]
        first_dots = int(round(data["first"] / 5))
        kept_dots = min(first_dots, int(round(data["kept"] / 5)))
        active_t = TABLE_WEEKS.get(s) == wk
        active_d = s in DESK_START and wk >= DESK_START[s] and 1 <= wk <= 12
        stroke = SAFFRON if active_t else (INDIGO if (s in DESK_SET and active_d) else "#E3E8F2")
        sw = 2.6 if stroke != "#E3E8F2" else 1.2
        parts.append(f"<rect x='{bx}' y='{by}' width='{bw}' height='{bh}' rx='14' fill='#fff' stroke='{stroke}' stroke-width='{sw}' filter='url(#sh)'/>")
        parts.append(f"<text x='{bx + 12}' y='{by + 20}' font-size='13' font-weight='800' fill='{NIGHT}'>Sector {s}</text>")
        homes = data["first"]
        parts.append(f"<text x='{bx + bw - 10}' y='{by + 20}' text-anchor='end' font-size='11' font-weight='700' fill='{MUTED}'>{homes:.0f}</text>")
        for k in range(50):
            r_, c_ = divmod(k, 10)
            dx, dy = bx + 14 + c_ * 11.2, by + 34 + r_ * 11.6
            if k < kept_dots:
                f = INDIGO
            elif k < first_dots:
                f = TEAL
            else:
                f = "#E8ECF4"
            parts.append(f"<circle cx='{dx:.1f}' cy='{dy:.1f}' r='3.9' fill='{f}'/>")
        # badges
        bxs = bx + bw - 6
        if s in TABLE_SET:
            on = active_t
            parts.append(f"<g transform='translate({bxs - 2},{by - 6})'><circle r='12' fill='{SAFFRON if on else '#fff'}' stroke='{SAFFRON}' stroke-width='2'/>"
                         f"<text y='4' text-anchor='middle' font-size='11' font-weight='800' fill='{'#fff' if on else SAFFRON}'>A</text></g>")
            if on:
                parts.append(f"<circle cx='{bxs - 2}' cy='{by - 6}' r='12' fill='none' stroke='{SAFFRON}' stroke-width='2'>"
                             f"<animate attributeName='r' from='12' to='24' dur='1.3s' repeatCount='indefinite'/>"
                             f"<animate attributeName='opacity' from='.9' to='0' dur='1.3s' repeatCount='indefinite'/></circle>")
        if s in DESK_SET:
            on = active_d
            parts.append(f"<g transform='translate({bxs - 30},{by - 6})'><circle r='12' fill='{INDIGO if on else '#fff'}' stroke='{INDIGO}' stroke-width='2'/>"
                         f"<text y='4' text-anchor='middle' font-size='11' font-weight='800' fill='{'#fff' if on else INDIGO}'>B</text></g>")
    parts.append("</svg>")
    return "".join(parts)


TAG = {"setup": ("#5D6886", "Prep"), "A": (SAFFRON, "Play A"), "B": (INDIGO, "Play B"), "C": (TEAL, "Play C"),
       "read": ("#8A5CC9", "Read"), "gate": (NIGHT, "Gate")}


def wk_name(w):
    return "Day 90" if w == 90 else (f"Week {w}" if w >= 1 else ("Go-live" if w == 0 else f"Week {w}"))


def render_frame(w, idx, rows, events, ph_map, ph_side):
    fr = rows[idx]
    wk = fr["week"]
    ph_map.markdown("<div class='mapwrap'>" + sector_svg(fr, wk) + "</div>", unsafe_allow_html=True)
    first = sum(v["first"] for v in fr["sectors"].values())
    kept = sum(v["kept"] for v in fr["sectors"].values())
    spend = fr["cum_spend"]
    cpr = spend / kept if kept > 0.5 else None
    phase = ("Prep", "#EEF1F8", MUTED) if wk <= 0 else (("Day 90 read", "#E6F6EE", GREEN) if wk == 90 else
                                                        (("Live", "#FFF3DA", "#B7741A") if wk < 6 else ("Gate passed", "#E6F6EE", GREEN)))
    if cpr:
        fill = min(100, cpr / VALUE_90 * 100)
        cp_html = (f"<div class='kpi wide'><div class='v'>{fmt_inr(cpr)} <small>per kept home so far</small></div>"
                   f"<div class='l'>A kept home brings in {fmt_inr(VALUE_90)} over 90 days · coupon ads cost {fmt_inr(COUPON_CPR)}</div>"
                   f"<div class='meter'><span style='width:{fill:.0f}%'></span><i style='left:99%'></i></div></div>")
    else:
        cp_html = (f"<div class='kpi wide'><div class='v'>— <small>per kept home</small></div>"
                   f"<div class='l'>Homes count as kept once they reach 3 orders in 21 days</div><div class='meter'><span style='width:0%'></span></div></div>")
    evs = [e for e in events if (e[0] <= wk)][-7:][::-1]
    feed = "".join(f"<div class='ev {'new' if e[0] == wk else ''}'><span class='w' style='background:{TAG[e[2]][0]}'>{('D90' if e[0] == 90 else ('W' + str(e[0])))}</span>"
                   f"<span>{e[1]}</span></div>" for e in evs)
    ph_side.markdown("".join(l.strip() for l in f"""
    <div class='wk'><span class='big'>{wk_name(wk)}</span><span class='ph2' style='background:{phase[1]};color:{phase[2]}'>{phase[0]}</span></div>
    <div class='kpis'>
      <div class='kpi'><div class='v'>{first:,.0f}</div><div class='l'>first orders</div></div>
      <div class='kpi'><div class='v'>{kept:,.0f}</div><div class='l'>kept homes</div></div>
      <div class='kpi'><div class='v'>{lakh(spend)}</div><div class='l'>spent so far</div></div>
      <div class='kpi'><div class='v'>{(fmt_inr(spend / first) if first else '—')}</div><div class='l'>CAC per first order</div></div>
      {cp_html}
    </div>
    <div class='feed'>{feed}</div>
    """.split("\n")), unsafe_allow_html=True)


with tab2:
    with st.container(key="card_d"):
        cA, cB, cC = st.columns([1.2, 2.6, 0.9])
        wave = cA.segmented_control("Wave", [1, 2, 3], default=1, format_func=lambda x: f"Wave {x}", key="wave") or 1
        rows, events = simulate(wave)
        pos_i = cB.select_slider("Week", options=list(range(len(FRAMES))), value=len(FRAMES) - 1,
                                 format_func=lambda i: wk_name(FRAMES[i]), key="wk")
        cC.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        play = cC.button("▶  Play the 12 weeks", key="play")
    m1, m2 = st.columns([2.05, 1], gap="medium")
    with m1:
        with st.container(key="card_e"):
            H(f"""<div class='eyebrow'>Pilot · Dwarka Expressway, Gurugram</div>
            <div class='h'>8 society tables, 2 move-in desks, share cards from week 3</div>""")
            ph_map = st.empty()
            H(f"""<div class='legend'><span><i style='background:{TEAL}'></i>First order (1 dot = 5 homes)</span>
            <span><i style='background:{INDIGO}'></i>Kept: 3 orders in 21 days</span>
            <span><i style='background:#fff;border:2px solid {SAFFRON}'></i>A · order-tonight table</span>
            <span><i style='background:#fff;border:2px solid {INDIGO}'></i>B · move-in desk</span>
            <span><i style='background:{NIGHT};border-radius:3px'></i>Hub</span></div>""")
            pw = PLAN[wave]
            a_, b_, c_ = pw["a"], pw["b"], pw["c"]
            H(f"""<div class='plays'>
              <div class='play' style='--c:{SAFFRON}'><div class='pt'>A · Order-tonight table</div><div class='pd'>Clubhouse gate, 7 to 9:30 PM, 3 evenings, tasting cups and a next-evening board</div>
                <div class='pn'><span><b>{fmt_inr(a_['total'] / a_['first'])}</b> CAC</span><span><b>{fmt_inr(a_['total'] / (a_['first'] * a_['ret']))}</b> per kept</span></div></div>
              <div class='play' style='--c:{INDIGO}'><div class='pt'>B · Move-in week desk</div><div class='pd'>Builder handover office, keys day, first-week kit of food and a test card</div>
                <div class='pn'><span><b>{fmt_inr(b_['total'] / b_['first'])}</b> CAC</span><span><b>{fmt_inr(b_['total'] / (b_['first'] * b_['ret']))}</b> per kept</span></div></div>
              <div class='play' style='--c:{TEAL}'><div class='pt'>C · Neighbour share card</div><div class='pd'>A resident hands a label card next door, thank-you only after 3 paid orders</div>
                <div class='pn'><span><b>{fmt_inr(c_['cac'])}</b> CAC</span><span><b>{fmt_inr(c_['cac'] / c_['ret'])}</b> per kept</span></div></div>
            </div>""")
    with m2:
        with st.container(key="card_f"):
            ph_side = st.empty()
    if play:
        for i in range(len(FRAMES)):
            render_frame(wave, i, rows, events, ph_map, ph_side)
            time.sleep(0.55 if FRAMES[i] >= 1 else 0.35)
    else:
        render_frame(wave, pos_i, rows, events, ph_map, ph_side)

    g1, g2 = st.columns([1.5, 1], gap="medium")
    with g1:
        with st.container(key="card_g"):
            H("<div class='eyebrow'>Week by week</div><div class='h'>First orders by play, and kept homes building up</div>")
            wks = [r["week"] for r in rows[:-1] if r["week"] >= 1]
            fig = go.Figure()
            for key, name in (("A", "A · table"), ("B", "B · move-in"), ("C", "C · share card")):
                fig.add_bar(x=wks, y=[r[key] for r in rows if 1 <= r["week"] <= 12], name=name, marker_color=PLAY_COL[key],
                            marker_line_width=0, hovertemplate="%{y:.0f}<extra>" + name + "</extra>")
            kept_line = [sum(v["kept"] for v in r["sectors"].values()) for r in rows if 1 <= r["week"] <= 12]
            fig.add_scatter(x=wks, y=kept_line, name="Kept homes (cumulative)", yaxis="y2", mode="lines+markers",
                            line=dict(color=NIGHT, width=3, shape="spline"), marker=dict(size=7, color=NIGHT))
            fig.update_layout(barmode="stack", height=300, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Plus Jakarta Sans", color=INK, size=12),
                              legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)), bargap=0.28,
                              xaxis=dict(title="Week", tickmode="linear", gridcolor=LINE, color=INK),
                              yaxis=dict(title="First orders", gridcolor=LINE, color=INK, rangemode="tozero"),
                              yaxis2=dict(title="Kept homes", overlaying="y", side="right", showgrid=False, color=INK,
                                          rangemode="tozero", tickformat=",.0f"))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with g2:
        with st.container(key="card_h"):
            H("<div class='eyebrow'>Each repeat gets cheaper</div><div class='h'>Cost per kept home, waves 1 to 3</div>")
            fig2 = go.Figure()
            xs = ["Wave 1", "Wave 2", "Wave 3"]
            cprs = [PLAN[w]["cpr"] for w in (1, 2, 3)]
            cacs = [PLAN[w]["cac"] for w in (1, 2, 3)]
            fig2.add_hrect(y0=0, y1=VALUE_90, fillcolor="rgba(34,160,107,.07)", line_width=0)
            fig2.add_hline(y=VALUE_90, line=dict(color=GREEN, dash="dash", width=2),
                           annotation_text=f"a kept home brings in {fmt_inr(VALUE_90)}", annotation_position="top left",
                           annotation_font=dict(color=GREEN, size=11))
            fig2.add_scatter(x=xs, y=cprs, mode="lines+markers+text", name="Per kept home", line=dict(color=INDIGO, width=4),
                             marker=dict(size=[16 if w == wave else 11 for w in (1, 2, 3)], color=INDIGO),
                             text=[fmt_inr(v) for v in cprs], textposition="top center", textfont=dict(color=INDIGO, size=13))
            fig2.add_scatter(x=xs, y=cacs, mode="lines+markers+text", name="CAC", line=dict(color=TEAL, width=3, dash="dot"),
                             marker=dict(size=9, color=TEAL), text=[fmt_inr(v) for v in cacs], textposition="bottom center",
                             textfont=dict(color=TEAL, size=12))
            fig2.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Plus Jakarta Sans", color=INK, size=12),
                               legend=dict(orientation="h", y=1.12, x=0), yaxis=dict(range=[0, 1400], gridcolor=LINE, color=INK, tickprefix="₹"),
                               xaxis=dict(color=INK))
            st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})

# ================================================================== TAB 3
PRESETS = {
    "Our plan": dict(g_first=10, g_rep=45, g_mov=24, g_shift=1200, g_share=13, g_cancel=0, g_recall=50),
    "Keep rate −10 pts": dict(g_first=10, g_rep=35, g_mov=24, g_shift=1200, g_share=13, g_cancel=0, g_recall=50),
    "RWAs lukewarm": dict(g_first=5, g_rep=40, g_mov=24, g_shift=1200, g_share=10, g_cancel=0, g_recall=45),
    "Strong start": dict(g_first=12, g_rep=52, g_mov=27, g_shift=1200, g_share=20, g_cancel=0, g_recall=58),
    "Bad weeks": dict(g_first=6, g_rep=26, g_mov=18, g_shift=1600, g_share=8, g_cancel=3, g_recall=30),
}
for k, v in PRESETS["Our plan"].items():
    st.session_state.setdefault(k, v)


def apply(name):
    for k, v in PRESETS[name].items():
        st.session_state[k] = v


with tab3:
    L, R = st.columns([1, 2.05], gap="medium")
    with L:
        with st.container(key="card_a2"):
            H("<div class='eyebrow'>Try a scenario</div><div class='h' style='margin-bottom:8px'>What judges usually ask</div>")
            pc = st.columns(2)
            for i, name in enumerate(PRESETS):
                pc[i % 2].button(name, key=f"pre_{i}", on_click=apply, args=(name,))
            H("<div style='height:6px'></div><div class='eyebrow' style='color:#2D4DB3'>Field reads</div>")
            g_first = st.slider("First orders per 100 flats, per table", 2, 18, key="g_first")
            g_rep = st.slider("Homes with 3 orders in 21 days, %", 15, 70, key="g_rep")
            g_mov = st.slider("Movers who order at the desk, %", 10, 40, key="g_mov")
            g_share = st.slider("Neighbour joins, % of first orders", 0, 30, key="g_share")
            g_shift = st.slider("Field associate cost per shift, ₹", 800, 2000, step=100, key="g_shift")
            H("<div class='eyebrow' style='color:#2D4DB3'>Ops reads</div>")
            g_cancel = st.slider("Item cancels with no note", 0, 5, key="g_cancel")
            g_recall = st.slider("Label recall in the one-tap poll, %", 10, 90, key="g_recall")

    res = wave_totals(conv_a=g_first / 100, fee=1000, kit=True, conv_b=g_mov / 100, share=g_share / 100, shift=g_shift,
                      d=(g_rep - 45) / 100)
    cac, cpr, kept = res["cac"], res["cpr"], res["kept"]

    def status3(v, stop_below, scale_at):
        return "red" if v < stop_below else ("green" if v >= scale_at else "amber")

    S = {
        "first": status3(g_first, 5, 10),
        "rep": status3(g_rep, 30, 45),
        "cac": "green" if cac <= 350 else ("amber" if cac <= 600 else "red"),
        "cancel": "green" if g_cancel == 0 else "red",
        "recall": status3(g_recall, 35, 50),
    }
    if S["cac"] == "red" or S["rep"] == "red":
        verdict, vcol, vline, vnext = "STOP", RED, "Rethink the plays before any more spend", "CAC or 3-in-21 crossed the stop line we wrote before the first table."
    elif all(v == "green" for v in S.values()):
        verdict, vcol, vline, vnext = "SCALE", GREEN, "Wave 2 goes to the next location", "All five numbers are green. Next: Golf Course Extension Road, same four-person team."
    else:
        verdict, vcol, vline, vnext = "FIX AND RERUN", AMBER, "Rerun 4 weeks in the same sectors", "Some numbers are amber or an ops number is red. We fix that part and test again before moving."
    SC = {"green": GREEN, "amber": AMBER, "red": RED}
    SN = {"green": "Scale", "amber": "Fix", "red": "Stop" }

    def bullet(name, note, v, lo, hi, zones, plan, st_key, shown):
        segs = "".join(f"<span style='width:{(b - a) / (hi - lo) * 100}%;background:{c}'></span>" for a, b, c in zones)
        p = (min(max(v, lo), hi) - lo) / (hi - lo) * 100
        pl = (plan - lo) / (hi - lo) * 100
        s = S[st_key]
        return (f"<div class='bul'><div class='n'>{name}<small>{note}</small></div>"
                f"<div class='bar'>{segs}<i class='pl' style='left:{pl}%'></i><i class='mk' style='left:{p}%'></i></div>"
                f"<div class='s' style='--c:{SC[s]};color:{SC[s]}'>{shown}</div></div>")

    zr, za, zg = "#F6C9C9", "#F8E2B8", "#C6E9D6"
    bl = "".join([
        bullet("First orders per 100 flats", "scale at 10, stop under 5", g_first, 0, 18, [(0, 5, zr), (5, 10, za), (10, 18, zg)], 10, "first", f"{g_first:g}"),
        bullet("3 orders in 21 days", "scale at 45%, stop under 30%", g_rep, 0, 70, [(0, 30, zr), (30, 45, za), (45, 70, zg)], 45, "rep", f"{g_rep}%"),
        bullet("CAC per first order", "scale at ₹350 or less, stop above ₹600", cac, 0, 800, [(0, 350, zg), (350, 600, za), (600, 800, zr)], PLAN[1]["cac"], "cac", fmt_inr(cac)),
        bullet("Item cancels with no note", "must stay at zero", g_cancel, 0, 5, [(0, 0.35, zg), (0.35, 5, zr)], 0, "cancel", f"{g_cancel}"),
        bullet("Label recall", "scale at 50%, fix under 35%", g_recall, 0, 90, [(0, 35, zr), (35, 50, za), (50, 90, zg)], 50, "recall", f"{g_recall}%"),
    ])
    margin = VALUE_90 - cpr
    payback = cpr / CM
    with R:
        with st.container(key="card_b2"):
            H(f"""
            <div class='verdict' style='background:linear-gradient(120deg,{vcol},{NIGHT} 140%)'>
              <div class='stamp2'>{verdict}</div>
              <div><div class='big'>{vline}</div><div class='sm'>{vnext}</div></div>
            </div>
            <div style='margin-top:10px'>{bl}</div>
            <div class='legend'><span><i style='background:{zg}'></i>scale</span><span><i style='background:{za}'></i>fix and rerun</span>
              <span><i style='background:{zr}'></i>stop</span><span><i style='background:#5D6886;border-radius:2px;width:3px'></i>our plan value</span>
              <span><i style='background:{NIGHT};border-radius:3px;width:5px'></i>this read</span></div>
            <div class='money'>
              <div class='mo hero'><div class='v'>{fmt_inr(cpr)}</div><div class='l'>cost per kept home (plan {fmt_inr(PLAN[1]['cpr'])})</div></div>
              <div class='mo'><div class='v' style='color:{GREEN if margin > 0 else RED}'>{fmt_inr(abs(margin))}</div><div class='l'>{'left from' if margin > 0 else 'more than'} the {fmt_inr(VALUE_90)} a kept home brings in</div></div>
              <div class='mo'><div class='v'>{kept:,.0f}</div><div class='l'>kept homes from {res['first']:,.0f} first orders</div></div>
              <div class='mo'><div class='v'>{payback:.0f} orders</div><div class='l'>to pay back one kept home at ₹{CM} each</div></div>
            </div>
            """)
            c_1, c_2 = st.columns([1.35, 1])
            with c_1:
                fig3 = go.Figure()
                names = ["This read", "Our plan", "Coupon app ads"]
                vals = [cpr, PLAN[1]["cpr"], COUPON_CPR]
                cols = [vcol, INDIGO, "#B8C0D3"]
                fig3.add_bar(y=names, x=[min(v, 1500) for v in vals], orientation="h", marker_color=cols,
                             text=[fmt_inr(v) if v <= 1500 else "" for v in vals],
                             textposition="outside", textfont=dict(size=13, color=INK), cliponaxis=False,
                             hovertemplate="%{x:,.0f}<extra></extra>")
                fig3.add_vline(x=VALUE_90, line=dict(color=GREEN, dash="dash", width=2))
                for nm, v in zip(names, vals):
                    if v > 1500:
                        fig3.add_annotation(x=1500, y=nm, text=f"<b>{fmt_inr(v)} ▸</b>", showarrow=False, xanchor="right",
                                            font=dict(color=INK, size=13), bgcolor="rgba(255,255,255,.85)")
                fig3.add_annotation(x=VALUE_90, y=1.18, yref="paper", text=f"brings in {fmt_inr(VALUE_90)}", showarrow=False,
                                    font=dict(color=GREEN, size=11))
                fig3.update_layout(height=210, margin=dict(l=10, r=20, t=26, b=10), paper_bgcolor="rgba(0,0,0,0)",
                                   plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Plus Jakarta Sans", color=INK, size=12),
                                   xaxis=dict(range=[0, 1500], gridcolor=LINE, tickprefix="₹", tickformat=",", color=INK),
                                   yaxis=dict(autorange="reversed", color=INK), showlegend=False, bargap=0.35)
                H("<div class='h' style='font-size:.92rem;margin-top:6px'>Cost per kept home</div>")
                st.plotly_chart(fig3, width="stretch", config={"displayModeBar": False})
            with c_2:
                mix = {k: v for k, v in res["mix"].items() if v > 0}
                fig4 = go.Figure(go.Pie(labels=list(mix), values=list(mix.values()), hole=.62, sort=False,
                                        marker=dict(colors=[INDIGO, BLUE, "#9DB3EE", SAFFRON, TEAL, "#8FD9D3"], line=dict(color="#fff", width=2)),
                                        textinfo="none", hovertemplate="%{label}: ₹%{value:,.0f}<extra></extra>"))
                fig4.add_annotation(text=f"<b>{lakh(res['cost'])}</b><br><span style='font-size:11px'>wave spend</span>",
                                    showarrow=False, font=dict(size=16, color=INK))
                fig4.update_layout(height=230, margin=dict(l=0, r=0, t=26, b=0), paper_bgcolor="rgba(0,0,0,0)",
                                   legend=dict(font=dict(size=10.5, color=INK), x=1, y=.5), showlegend=True,
                                   font=dict(family="Plus Jakarta Sans"))
                H("<div class='h' style='font-size:.92rem;margin-top:6px'>Where the money goes · no cash to customers</div>")
                st.plotly_chart(fig4, width="stretch", config={"displayModeBar": False})
