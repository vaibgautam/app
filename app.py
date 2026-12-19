import datetime as dt
import json
import time
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

import gspread
import plotly.graph_objects as go
import requests
import streamlit as st
from google.oauth2.service_account import Credentials

st.set_page_config("DS Progress Dashboard", page_icon=":bar_chart:", layout="wide")
TZ = ZoneInfo("Asia/Kolkata")  # change if most users are elsewhere
TD = dt.timedelta
# id, name, colour, default playlist, default items per day
TRACKERS = [
    ("py", "Python", "#a6e85b", "https://youtube.com/playlist?list=PLZoTAELRMXVNUL99R4bDlVYsncUNvwUBB", 4),
    ("ml", "ML", "#2dd4bf", "https://youtube.com/playlist?list=PLTDARY42LDV7WGmlzZtY-w9pemyPrKNUZ", 2),
    ("st", "Statistics", "#fbbf24", "https://youtube.com/playlist?list=PLTDARY42LDV6YHSRo669_uDDGmUEmQnDJ", 2),
    ("ds", "Data skills", "#a78bfa", "", 1),
]
NAME = {t[0]: t[1] for t in TRACKERS}
COL = {t[0]: t[2] for t in TRACKERS}
ORDER = ["py", "ds", "st", "ml"]  # schedule order: each tracker starts after the previous one
PY = ["Complete Road Map To Be Expert In Python- Follow My Way", "Tutorial 1- Anaconda Installation and Python Basics", "Why Python is the Best Programming Language For Machine Learning?", "Tutorial 2 - Python List and Boolean Variables", "Tutorial 3- Python Sets, Dictionaries and Tuples", "Tutorial 4 - Numpy and Inbuilt Functions Tutorial", "Tutorial 5- Pandas, Data Frame and Data Series Part-1", "Tutorial 6- Pandas,Reading CSV files With Various Parameters- Part 2", "Tutorial 7- Pandas-Reading JSON,Reading HTML, Read PICKLE, Read EXCEL Files- Part 3", "Tutorial 8- Matplotlib (Simple Visualization Library)", "Tutorial 9- Seaborn Tutorial- Distplot, Joinplot, Pairplot Part 1", "Tutorial 10- Seaborn- Countplot(), Violinplot(), Boxplot()- Part2", "How To Become Expertise in Exploratory Data Analysis", "Tutorial 11-Exploratory Data Analysis(EDA) of Titanic dataset", "Tutorial 12- Python Functions, Positional and Keywords Arguments", "Tutorial 13- Python Lambda Functions", "Tutorial 15- Map Functions using Python", "Tutorial 16- Filter Functions In Python", "Tutorial 17- Python List Comprehension", "Tutorial 18- Python Advanced String Formatting", "Tutorial 19- Python Iterables vs Iterators", "Tutorial 20- How To Import All Important Python Data Science Libraries Using Pyforest", "Tutorial 21- Python OOPS Tutorial- Classes, Variables, Methods and Objects", "Advanced Python- Exception Handling Detailed Explanation In Python", "Advanced Python Series- Custom Exception Handling In Python", "Advance Python Series- Inheritance In Python", "Advance Python Series-Magic Methods In Classes", "Advanced Python Series- Assert Statement In Python", "Advanced Python Series - Iterators Vs Generators", "Advance Python-Decorators Indepth Implementation", "Python Series- is Vs == Indepth Explanation- Boolean Evaluation", "60 Python Projects With Source Code- Solved And Explained", "Shallow Copy Vs Deep Copy in Python", "How To Speed Up Pandas By 4X Times- Modin Pandas Library", "Class Variables And Class Methods In Python", "Python Advance Series- Static Methods Indepth Understanding And Implementation In Python", "Advance Python Series- Multiple Inheritance In Python", "Python Eval Function- Evaluating Python Expressions Dynamically", "Advance House Price Prediction- Exploratory Data Analysis- Part 1", "Advance House Price Prediction- Exploratory Data Analysis- Part 2", "Advance House Price Prediction-Feature Engineering Part 1", "Advance House Price Prediction-Feature Engineering Part 2", "Advance House Price Prediction-Feature Selection", "Advance Python Series-Asynchronous Execution(Parallel Execution) With Thread Using Python", "Vulture Library- How To Find Unused And Dead Code In Python Projects", "Python Zip Function- Easy Parallel Iteration for Multiple Iterators", "Pdf Password Protection Using Python", "PIP Freeze- Creating Packages(Requirements.txt) For The Application", "Logging Implementation In Python", "Secure Hash Algorithms Using Python- SHA256,SHA384,SHA224,SHA512,SHA1- Hashing In BlockChain", "Numba Library- Let's Make Python Faster", "10 Tips To Learn Python Efficiently And Effectively", "Advance Python Series- Public Private And Protected Access Modifiers", "Top 7 Best Extensions In VSCode For Python Programming That I Use For Data Science Projects", "What’s New In Python 3.10? Discussing All The New Features", "Python – Different Ways To Import Module From Different Directory"]
DS = ["NumPy arrays and indexing", "NumPy broadcasting and math ops", "NumPy practice exercises",
      "pandas: DataFrames, selecting, filtering", "pandas: groupby, merge, pivot",
      "pandas: cleaning missing data and dates", "matplotlib and seaborn", "EDA on a Kaggle dataset",
      "EDA write-up on GitHub", "SQL: joins, subqueries, CTEs", "SQL: window functions",
      "SQL: aggregations and CASE WHEN", "SQL: cohort, funnel, retention queries", "SQL interview question set"]
QUOTES = [
    "Small steps every day beat big bursts once a month.",
    "You don’t need to feel ready. You need to open the laptop.",
    "Consistency is a skill, and you’re training it right now.",
    "One tutorial finished is worth ten bookmarked.",
    "Be a little better than yesterday’s version of you.",
    "Every expert you admire once struggled with the same basics.",
    "Discipline is choosing what you want most over what you want now.",
    "Progress is quiet. Keep showing up and it gets loud.",
    "Build something small today. Tomorrow’s skills come from it.",
    "Your streak is proof of who you’re becoming.",
    "Don’t compare chapter one of your journey to someone’s chapter twenty.",
    "Curiosity plus patience beats talent that quits.",
    "Done is better than perfect. Tick the box and move on.",
    "The best time to learn was last year. The second best is today.",
    "Hard days count double. Show up anyway.",
]


def secret(k):
    try:
        return st.secrets.get(k)
    except Exception:  # no secrets.toml: demo mode
        return None


HAS_AUTH, HAS_SHEET = secret("auth") is not None, secret("SHEET_ID") is not None

st.markdown("""<style>
.stApp{background:#050806;color:#f2f7ee}
.stApp:before{content:"";position:fixed;inset:0;pointer-events:none;background-image:linear-gradient(rgba(166,232,91,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(166,232,91,.07) 1px,transparent 1px);background-size:56px 56px;-webkit-mask-image:linear-gradient(#000,transparent 70%);mask-image:linear-gradient(#000,transparent 70%)}
header[data-testid=stHeader]{background:transparent}
.block-container{max-width:1600px;padding-top:2rem}
.stTabs [data-baseweb=tab-list]{background:#fff;border-radius:40px;padding:6px;gap:2px;width:fit-content;margin:0 auto 18px}
.stTabs [data-baseweb=tab]{border-radius:30px;padding:6px 18px;height:auto}
.stTabs [data-baseweb=tab] p{color:#16200f;font-weight:500}
.stTabs [aria-selected=true]{background:#dff5c0}
.stTabs [data-baseweb=tab-highlight],.stTabs [data-baseweb=tab-border]{display:none}
.stButton>button,.stFormSubmitButton>button{border-radius:30px;border:1px solid #1c2e1a;background:#0a110a;color:#f2f7ee}
.stButton>button:hover{border-color:#a6e85b;color:#a6e85b;box-shadow:0 0 18px rgba(166,232,91,.35)}
button[kind=primary]{background:linear-gradient(#b9f26a,#8bd13f)!important;color:#0a1a05!important;border:0!important;box-shadow:0 0 22px rgba(166,232,91,.35)}
.hd{text-align:center;margin:6px 0 18px}
.hd h1{font-size:2.2rem;margin:.4rem 0 0}
.tag{font-size:12px;color:#8a9a82;border:1px solid #1c2e1a;border-radius:20px;padding:2px 14px;background:#0a110a}
.chip{background:#fff;color:#16200f;border-radius:30px;padding:6px 16px;font-weight:600}
.q{background:linear-gradient(180deg,#112012,#0a110a);border:1px solid #1c2e1a;border-radius:16px;padding:14px 20px;text-align:center;margin:0 0 18px;box-shadow:0 0 22px rgba(166,232,91,.12)}
.q small{color:#a6e85b;letter-spacing:.08em;text-transform:uppercase}
.tile{background:linear-gradient(180deg,#112012,#0a110a);border:1px solid #1c2e1a;border-radius:16px;padding:16px}
.tile b{font-size:1.8rem;color:#a6e85b;display:block}
.tile span{color:#8a9a82;font-size:13px}
</style>""", unsafe_allow_html=True)


# ---------- storage (Google Sheet, one row per user) ----------
@st.cache_resource
def ws():
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]), scopes=["https://www.googleapis.com/auth/spreadsheets"])
    sh = gspread.authorize(creds).open_by_key(st.secrets["SHEET_ID"])
    try:
        return sh.worksheet("progress")
    except gspread.WorksheetNotFound:
        w = sh.add_worksheet("progress", 1000, 4)
        w.append_row(["email", "name", "state", "updated"])
        return w


def load(email):
    w = ws()
    cell = w.find(email, in_column=1)
    return json.loads(w.cell(cell.row, 3).value or "{}") if cell else {}


def save():
    if not HAS_SHEET:
        return
    w, s = ws(), st.session_state
    row = [s.email, s.uname, json.dumps(S), dt.datetime.now(TZ).isoformat()]
    cell = w.find(s.email, in_column=1)
    if cell:
        w.update(values=[row], range_name=f"A{cell.row}:D{cell.row}")
    else:
        w.append_row(row)


# ---------- login ----------
if HAS_AUTH:
    if not st.user.is_logged_in:
        st.markdown("<div class='hd' style='margin-top:12vh'><span class='tag'>Welcome</span><h1>Data Scientist Progress Dashboard</h1>"
                    "<p style='color:#8a9a82'>Track playlists, build streaks, and keep your progress saved to your account.</p></div>", unsafe_allow_html=True)
        _, mid, _ = st.columns([2, 1, 2])
        mid.button("Continue with Google", type="primary", on_click=st.login, width="stretch")
        st.stop()
    email, uname = st.user.email, st.user.name or st.user.email
else:
    email, uname = "demo@local", "Guest"

if "S" not in st.session_state:
    s = load(email) if HAS_SHEET else {}
    s.setdefault("start", dt.datetime.now(TZ).date().isoformat())
    s.setdefault("links", {t[0]: t[3] for t in TRACKERS})
    s.setdefault("per", {t[0]: t[4] for t in TRACKERS})
    for k, v in (("done", {}), ("ov", {}), ("ex", [])):
        s.setdefault(k, v)
    st.session_state.update(S=s, email=email, uname=uname)
S = st.session_state.S
START = dt.date.fromisoformat(S["start"])
TODAY = dt.datetime.now(TZ).date()
TI = max((TODAY - START).days, 0)


# ---------- playlists ----------
def pid(url):
    return parse_qs(urlparse(url).query).get("list", [None])[0]


@st.cache_data(ttl=86400, show_spinner="Reading playlist…")
def titles_for(p):
    key = secret("YOUTUBE_API_KEY")
    out = []
    if key:  # official API: reliable on cloud hosts
        tok = None
        while True:
            r = requests.get("https://www.googleapis.com/youtube/v3/playlistItems", timeout=20, params=dict(
                part="snippet", playlistId=p, maxResults=50, pageToken=tok, key=key)).json()
            if "error" in r:
                raise RuntimeError(r["error"]["message"])
            out += [i["snippet"]["title"] for i in r["items"] if i["snippet"]["title"] not in ("Private video", "Deleted video")]
            tok = r.get("nextPageToken")
            if not tok:
                return out
    import yt_dlp  # fallback, may be blocked on some cloud IPs
    with yt_dlp.YoutubeDL({"extract_flat": True, "quiet": True, "skip_download": True}) as y:
        info = y.extract_info(f"https://www.youtube.com/playlist?list={p}", download=False)
    return [e["title"] for e in info["entries"] if e and e.get("title") not in ("[Private video]", "[Deleted video]")]


def items(tid):
    p = pid(S["links"].get(tid, ""))
    bad = st.session_state.setdefault("bad", {})  # don't retry a failing playlist on every click
    if p and p not in bad:
        try:
            return titles_for(p)
        except Exception as e:
            bad[p] = str(e)[:120]
    if p in bad:
        st.warning(f"{NAME[tid]}: couldn’t read the playlist ({bad[p]}). Add a YOUTUBE_API_KEY secret or check the link.")
    return PY if tid == "py" else DS if tid == "ds" else []


ITEMS = {t[0]: items(t[0]) for t in TRACKERS}
PER = {t: max(1, int(S["per"].get(t, 1))) for t in NAME}
OFF, o = {}, 0
for t in ORDER:
    OFF[t] = o
    o += -(-len(ITEMS[t]) // PER[t])


def eff(tid, i):
    return S["ov"].get(f"{tid}:{i}", OFF[tid] + i // PER[tid])


def isdone(tid, i):
    return f"{tid}:{i}" in S["done"]


def counts(tid=None, items_only=False):
    c = {}
    for k, d in S["done"].items():
        if not tid or k.startswith(tid + ":"):
            c[d] = c.get(d, 0) + 1
    if not items_only:
        for e in S["ex"]:
            if e["done"] and (not tid or e["tid"] == tid):
                c[e["done"]] = c.get(e["done"], 0) + 1
    return {dt.date.fromisoformat(k): v for k, v in c.items()}


def streaks():
    c, run, best, d = counts(), 0, 0, START
    while d <= TODAY:
        run = run + 1 if c.get(d) else 0
        best, d = max(best, run), d + TD(1)
    cur, d = 0, TODAY if c.get(TODAY) else TODAY - TD(1)
    while c.get(d) and d >= START:
        cur, d = cur + 1, d - TD(1)
    return cur, best


# ---------- callbacks ----------
def tog(k, wk):
    if st.session_state[wk]:
        S["done"][k] = TODAY.isoformat()
    else:
        S["done"].pop(k, None)
    save()


def tog_ex(i, wk):
    S["ex"][i]["done"] = TODAY.isoformat() if st.session_state[wk] else None
    save()


def box(label, k, wk):
    st.session_state[wk] = k in S["done"]
    st.checkbox(label, key=wk, on_change=tog, args=(k, wk))


# ---------- charts ----------
def series(c, mode):
    n = max((TODAY - START).days, 13)
    if mode == "Day":
        days = [START + TD(i) for i in range(n + 1)]
        return [d.strftime("%d %b") for d in days], [c.get(d, 0) for d in days]
    if mode == "Week":
        w = max((TODAY - START).days // 7 + 1, 4)
        v = [0] * w
        for d, x in c.items():
            if 0 <= (d - START).days // 7 < w:
                v[(d - START).days // 7] += x
        return [f"W{i + 1}" for i in range(w)], v
    m = max((TODAY.year - START.year) * 12 + TODAY.month - START.month + 1, 3)
    lab = [dt.date(START.year + (START.month - 1 + i) // 12, (START.month - 1 + i) % 12 + 1, 1).strftime("%b %y") for i in range(m)]
    v = [0] * m
    for d, x in c.items():
        i = (d.year - START.year) * 12 + d.month - START.month
        if 0 <= i < m:
            v[i] += x
    return lab, v


def style(fig, h):
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color="#8a9a82"), showlegend=False)
    fig.update_xaxes(showgrid=False, fixedrange=True)
    fig.update_yaxes(gridcolor="#16261a", zeroline=False, fixedrange=True, rangemode="tozero")
    return fig


def bar_fig(c, color, mode):
    x, y = series(c, mode)
    fig = go.Figure(go.Bar(x=x, y=y, marker_color=color, marker_line_width=0, opacity=.95,
                           text=[v or "" for v in y], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y} done<extra></extra>"))
    if mode == "Day" and len(y) > 3:  # 3-day trend line
        avg = [sum(y[max(0, i - 2):i + 1]) / len(y[max(0, i - 2):i + 1]) for i in range(len(y))]
        fig.add_scatter(x=x, y=avg, mode="lines", line=dict(color="#f2f7ee", width=1.5, dash="dot", shape="spline"),
                        hoverinfo="skip")
    fig.update_layout(barcornerradius=8, bargap=.35)
    return style(fig, 260)


def heat_fig():
    c, weeks = counts(), 30
    s = START - TD((START.weekday() + 1) % 7)
    z = [[None] * weeks for _ in range(7)]
    tx = [[""] * weeks for _ in range(7)]
    for w in range(weeks):
        for d in range(7):
            day = s + TD(w * 7 + d)
            tx[d][w] = day.strftime("%d %b %Y")
            if START <= day <= TODAY:
                z[d][w] = c.get(day, 0)
    fig = go.Figure(go.Heatmap(z=z, text=tx, y=["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], xgap=4, ygap=4, showscale=False,
                               zmin=0, zmax=6, hovertemplate="%{text}: %{z} done<extra></extra>",
                               colorscale=[[0, "#14211a"], [.2, "#1f3d12"], [.5, "#3f7a1f"], [.75, "#7bc43f"], [1, "#b9f26a"]]))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(autorange="reversed")
    return style(fig, 230)


def line_fig():
    fig, n = go.Figure(), max((TODAY - START).days, 0)
    for (tid, nm, col, _, _), dash in zip(TRACKERS, ["solid", "dash", "dot", "dashdot"]):
        tot, c, cum, ys = len(ITEMS[tid]), counts(tid, True), 0, []
        for i in range(n + 1):
            cum += c.get(START + TD(i), 0)
            ys.append(cum / tot * 100 if tot else 0)
        fig.add_scatter(x=[START + TD(i) for i in range(n + 1)], y=ys, name=nm, mode="lines+markers", line=dict(color=col, width=3, dash=dash),
                        marker=dict(size=[0] * n + [9]), hovertemplate=nm + ": %{y:.0f}%<extra></extra>")
    style(fig, 260).update_layout(showlegend=True, legend=dict(orientation="h", y=-.2))
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    return fig


# ---------- pages ----------
def tile(label, value):
    return f"<div class='tile'><b>{value}</b><span>{label}</span></div>"


def home():
    cur, best = streaks()
    dn = sum(sum(isdone(t, i) for i in range(len(ITEMS[t]))) for t in NAME)
    tot = sum(len(v) for v in ITEMS.values())
    st.markdown(f"<div class='hd'><span class='tag'>Home</span><h1>Your progress at a glance</h1><div style='color:#8a9a82'>Day {TI + 1} · {TODAY.strftime('%A, %d %B %Y')}</div></div>", unsafe_allow_html=True)
    for col, (lbl, v) in zip(st.columns(4), [("items done", f"{dn}/{tot}"), ("day streak", cur), ("best streak", best), ("done today", counts().get(TODAY, 0))]):
        col.markdown(tile(lbl, v), unsafe_allow_html=True)
    st.write("")
    for col, t in zip(st.columns(4), TRACKERS):
        d = sum(isdone(t[0], i) for i in range(len(ITEMS[t[0]])))
        col.markdown(tile(f"{t[1]} · {len(ITEMS[t[0]])} items", f"{d}"), unsafe_allow_html=True)
    a, b = st.columns(2)
    a.subheader("Consistency")
    a.plotly_chart(heat_fig(), width="stretch", config={"displayModeBar": False})
    b.subheader("Progress over time")
    b.plotly_chart(line_fig(), width="stretch", config={"displayModeBar": False})
    st.subheader("Done per " + {"Day": "day", "Week": "week", "Month": "month"}[mode := st.radio("View", ["Day", "Week", "Month"], horizontal=True, key="m_home", label_visibility="collapsed")])
    for pair in (TRACKERS[:2], TRACKERS[2:]):
        for col, t in zip(st.columns(2), pair):
            col.markdown(f"**{t[1]}**")
            col.plotly_chart(bar_fig(counts(t[0]), t[2], mode), width="stretch", config={"displayModeBar": False}, key=f"b_{t[0]}")
    with st.popover("Reset my progress"):
        st.write("This clears every tick, extra topic and your start date. Your playlist links stay.")
        if st.button("Yes, reset everything", type="primary"):
            S.update(done={}, ov={}, ex=[], start=TODAY.isoformat())
            save()
            st.rerun()


def tracker(tid):
    its, color, per = ITEMS[tid], COL[tid], PER[tid]
    done = sum(isdone(tid, i) for i in range(len(its)))
    st.markdown(f"<div class='hd'><span class='tag'>Tracker</span><h1>{NAME[tid]}</h1><div style='color:#8a9a82'>"
                f"{done} of {len(its)} done · {per} per day · starts {(START + TD(OFF[tid])).strftime('%d %b')}</div></div>", unsafe_allow_html=True)
    st.progress(done / len(its) if its else 0)
    with st.expander("Playlist settings"):
        link = st.text_input("YouTube playlist link", S["links"].get(tid, ""), key=f"lk_{tid}")
        pr = st.number_input("Items per day", 1, 30, per, key=f"pr_{tid}")
        if st.button("Load playlist", type="primary", key=f"ld_{tid}"):
            if link != S["links"].get(tid, ""):  # new playlist: old ticks no longer match
                for d in ("done", "ov"):
                    S[d] = {k: v for k, v in S[d].items() if not k.startswith(tid + ":")}
                S["ex"] = [e for e in S["ex"] if e["tid"] != tid]
            S["links"][tid], S["per"][tid] = link, int(pr)
            save()
            st.rerun()
    a, b = st.columns(2)
    with a:
        st.subheader("Today’s to-dos")
        shown = False
        for i, t in enumerate(its):
            e = eff(tid, i)
            if e == TI or (e < TI and not isdone(tid, i)):
                box(f"**#{i + 1}** {t}" + (" · carry-over" if e < TI else ""), f"{tid}:{i}", f"t_{tid}_{i}")
                shown = True
        for j, e in enumerate(S["ex"]):
            if e["tid"] == tid and (e["day"] == TODAY.isoformat() or not e["done"]):
                wk = f"x_{j}"
                st.session_state[wk] = bool(e["done"])
                st.checkbox(f"**Extra** {e['t']}", key=wk, on_change=tog_ex, args=(j, wk))
                shown = True
        if not shown:
            st.caption("Nothing scheduled today. Pull one in or add your own topic.")
        nxt = next((i for i in range(len(its)) if not isdone(tid, i) and eff(tid, i) > TI), None)
        if nxt is not None and st.button("Pull next item into today", key=f"pl_{tid}"):
            S["ov"][f"{tid}:{nxt}"] = TI
            save()
            st.rerun()
        with st.form(f"ef_{tid}", clear_on_submit=True):
            t = st.text_input("Extra topic you studied today")
            if st.form_submit_button("Add extra") and t.strip():
                S["ex"].append(dict(tid=tid, t=t.strip(), day=TODAY.isoformat(), done=None))
                save()
                st.rerun()
    with b:
        st.subheader("Day by day")
        mode = st.radio("View", ["Day", "Week", "Month"], horizontal=True, key=f"m_{tid}", label_visibility="collapsed")
        st.plotly_chart(bar_fig(counts(tid), color, mode), width="stretch", config={"displayModeBar": False}, key=f"bb_{tid}")
    with st.expander("All items", expanded=False):
        cols = st.columns(3)
        for i, t in enumerate(its):
            with cols[i % 3]:
                box(f"**#{i + 1}** {t} · {(START + TD(eff(tid, i))).strftime('%d %b')}", f"{tid}:{i}", f"a_{tid}_{i}")


# ---------- layout ----------
l, mid, r = st.columns([5, 3, 1.3], vertical_alignment="center")
l.markdown("**DS Progress**")
mid.markdown(f"<div style='text-align:right'><span class='chip'>{uname}</span></div>", unsafe_allow_html=True)
if HAS_AUTH:
    r.button("Log out", on_click=st.logout)
else:
    r.caption("Demo mode")
st.markdown(f"<div class='q'><small>Thought for now</small><div style='font-size:1.1rem;margin-top:4px'>{QUOTES[int(time.time() // (5 * 3600)) % len(QUOTES)]}</div></div>", unsafe_allow_html=True)
tabs = st.tabs(["Home", "Python", "ML", "Statistics", "Data skills"])
with tabs[0]:
    home()
for tab, tid in zip(tabs[1:], ["py", "ml", "st", "ds"]):
    with tab:
        tracker(tid)
