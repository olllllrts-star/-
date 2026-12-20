import json, hmac, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go, lightgbm as lgb
from core import *
from style import *

st.set_page_config(page_title="CORPFIN", page_icon=":material/account_balance:", layout="wide", initial_sidebar_state="expanded")
html(CSS)
DATA = Path(__file__).parent / "data"

# ── 로그인 ────────────────────────────────
def password():
    try: return st.secrets["APP_PASSWORD"]
    except Exception: return "kmis"
if not st.session_state.get("login"):
    _, mid, _ = st.columns([1, 1.1, 1])
    with mid:
        st.write(""); st.write(""); st.write("")
        with st.container(key="card_login"):
            html('<div class="cf pt" style="letter-spacing:.08em">CORPFIN</div><div class="cf ps">Turn a declined business loan into terms you can approve.</div>')
            with st.form("login_form", border=False):
                pw = st.text_input("Password", type="password")
                go_in = st.form_submit_button("Sign in", type="primary", width="stretch")
            if go_in and hmac.compare_digest(pw.encode(), password().encode()): st.session_state.login = True; st.rerun()
            elif go_in: st.error("That password is not correct. Please try again.")
    st.stop()

# ── 데이터, 모델, 공유 상태 ────────────────
@st.cache_resource
def load():
    return json.loads((DATA/"meta.json").read_text()), lgb.Booster(model_str=(DATA/"model.txt").read_text()), pd.read_csv(DATA/"sector.csv"), pd.read_csv(DATA/"portfolio.csv")
META, MODEL, SECTOR, PORT = load()
ss = st.session_state
CASES = {
    "New restaurant, California": dict(amount=180_000, rate=9.5, term=60, g=50, cash=42_000, employees=6, is_new="New", franchise="No", line="No", same_state="No", urban="Urban", sector="72", state="CA"),
    "Established clinic, Texas": dict(amount=250_000, rate=9.5, term=84, g=75, cash=95_000, employees=18, is_new="Existing", franchise="No", line="No", same_state="Yes", urban="Urban", sector="62", state="TX"),
    "Small trucking firm, Ohio": dict(amount=60_000, rate=10.0, term=48, g=50, cash=26_000, employees=3, is_new="Existing", franchise="No", line="Yes", same_state="No", urban="Rural", sector="48-49", state="OH"),
    "Online retailer, Florida": dict(amount=40_000, rate=10.0, term=48, g=50, cash=20_000, employees=2, is_new="New", franchise="No", line="Yes", same_state="No", urban="Urban", sector="44-45", state="FL")}
ss.setdefault("app", dict(CASES["New restaurant, California"])); ss.setdefault("case", "New restaurant, California")
ss.setdefault("econ", "Normal (2004)")
ss.setdefault("pol", dict(prime=.0675, fund=.04, opex=.015, setup=1500, target=.01, dscr=1.25, pd_cap=.35))
P = ss.pol
usd = lambda v: f"-${abs(v):,.0f}" if v < 0 else f"${v:,.0f}"
pct = lambda v, n=1: f"{v:.{n}%}"

def frame(a):
    return pd.DataFrame([dict(amount=a["amount"], employees=a["employees"], is_new=a["is_new"] == "New", franchise=a["franchise"] == "Yes", line="Y" if a["line"] == "Yes" else "N",
                              same_state=a["same_state"] == "Yes", urban=a["urban"], sector=a["sector"], state=a["state"])])
def evaluate(a):
    """신청서 한 건 → 부도확률, 심사 결과, 역제안"""
    X = build_X(frame(a), META["cats"]); s = float(MODEL.predict(X, raw_score=True)[0]); p = float(to_pd(s, META["base"][ss.econ], META["a"], META["b"]))
    line = a["line"] == "Yes"; req = dict(amount=a["amount"], rate=a["rate"]/100, term=a["term"], g=a["g"]/100, cash=a["cash"])
    e = check(req, p, float(lgd_of(req["amount"], line, META["lgd"])), P, META["timing"])
    offers = {} if all(e["ok"].values()) else redesign(req, p, line, P, META["timing"], META["lgd"])
    return X, s, p, req, e, offers, "Approve" if all(e["ok"].values()) else "Counteroffer" if offers else "Decline"
def econ_picker(col): ss.econ = col.selectbox("Economic scenario", list(META["base"]), index=list(META["base"]).index(ss.econ), help="Sets the average default rate to that of loans approved in the given year.")
WHY = {"Approve": "The requested terms pass every check", "Counteroffer": "Fails as requested, works on other terms", "Decline": "No terms within the limits pass"}

# ── 1. Overview ───────────────────────────
def overview():
    header("Overview", f"{META['n']:,} US small-business loans approved 2001–2010, guaranteed by the Small Business Administration (SBA)")
    k = st.columns(4); m = META["metrics"]["LightGBM"]
    kpi(k[0], "Loans analyzed", f"{META['n']:,}", f"from {META['n_raw']:,} records", "b")
    kpi(k[1], "Historical default rate", pct(META["default"]), "charged off, 2001–2010", "p")
    kpi(k[2], "Bank losses in riskiest 20%", pct(dict(map(tuple, META["lift"]))[20]), f"of actual losses, {META['n_test']:,} test loans", "b")
    kpi(k[3], "Default rate, riskiest 10%", pct(m["Default rate, top 10%"]), "among test loans the model ranks highest")
    st.write(""); a, b = st.columns([1.15, 1])
    with a.container(key="card_year"):
        title("Default rate by approval year", "The economy moves risk as much as the borrower does, so the model separates the two")
        y = META["year"]; chart(go.Figure(go.Scatter(x=list(y), y=list(y.values()), mode="lines+markers", line=dict(color=BLUE, width=2.5), fill="tozeroy", fillcolor="rgba(114,155,203,.14)", hovertemplate="%{x}: %{y:.1%}<extra></extra>")), 330, pct="y")
    with b.container(key="card_sector"):
        title("Default rate by sector", "Sectors with at least 1,000 loans")
        s = SECTOR[(SECTOR["size"] >= 1000) & SECTOR.sector.isin(list(SECTORS))].sort_values("mean")
        chart(go.Figure(go.Bar(x=s["mean"], y=s.sector.map(SECTORS), orientation="h", marker_color=PURPLE, customdata=s["size"], hovertemplate="%{y}<br>%{x:.1%} of %{customdata:,} loans<extra></extra>")), 330, pct="x")
    st.write("")
    with st.container(key="card_how"):
        title("How CORPFIN decides", "The model judges the borrower. Finance rules judge the terms.")
        table(pd.DataFrame([("1. Score", "Estimate the probability of default from the borrower's profile", "Application Review"), ("2. Check", "Test repayment capacity, bank profit and program limits", "Application Review"),
            ("3. Redesign", "Search amount, term, rate and guarantee for terms that pass", "Restructuring Lab"), ("4. Stress", "Re-run the decision in a downturn", "Stress Test")], columns=["Step", "What happens", "Page"]))

# ── 2. Application Review ─────────────────
def review():
    header("Application Review", "Enter a loan request and see whether it passes")
    def use_case(): ss.app = dict(CASES[ss.case_w]); ss.case = ss.case_w; ss.ver = ss.get("ver", 0) + 1
    c = st.columns([1.2, 1, 1]); c[0].selectbox("Example application (fictional)", list(CASES), index=list(CASES).index(ss.case), key="case_w", on_change=use_case); econ_picker(c[1])
    a = ss.app; v = ss.get("ver", 0); yn = lambda col, lab, key, opt, h=None: col.selectbox(lab, opt, index=opt.index(a[key]), key=f"{key}{v}", help=h)
    with st.expander("Edit application"):
        with st.form(f"form{v}", border=False):
            n = {}; c = st.columns(5)
            n["amount"] = c[0].number_input("Loan amount ($)", 5_000, 5_000_000, a["amount"], 5_000); n["term"] = c[1].number_input("Term (months)", 12, 120, a["term"], 12)
            n["rate"] = c[2].number_input("Interest rate (%)", 5.0, 14.0, float(a["rate"]), .25); n["g"] = c[3].number_input("SBA guarantee (%)", 0, 85, a["g"], 5)
            n["cash"] = c[4].number_input("Annual operating cash flow ($)", 1_000, 10_000_000, a["cash"], 1_000, help="Cash the business generates each year before loan payments.")
            c = st.columns(5); n["employees"] = c[0].number_input("Employees", 0, 5_000, a["employees"]); n["is_new"] = yn(c[1], "Business age", "is_new", ["Existing", "New"])
            n["sector"] = c[2].selectbox("Sector", list(SECTORS), index=list(SECTORS).index(a["sector"]), format_func=SECTORS.get, key=f"sector{v}")
            S_ = [s for s in META["cats"]["state"] if s != "U"]; n["state"] = yn(c[3], "State", "state", S_); n["urban"] = yn(c[4], "Location", "urban", ["Urban", "Rural"])
            c = st.columns(5); n["line"] = yn(c[0], "Revolving credit line", "line", ["No", "Yes"]); n["franchise"] = yn(c[1], "Franchise", "franchise", ["No", "Yes"]); n["same_state"] = yn(c[2], "In-state lender", "same_state", ["Yes", "No"], "Is the bank in the same state as the borrower?")
            if st.form_submit_button("Review application", type="primary"): ss.app = n; ss.ver = v + 1; st.rerun()
    X, s, p, req, e, offers, dec = evaluate(ss.app); k = st.columns(4); base = META["base"][ss.econ]
    kpi(k[0], "Decision", badge(dec), WHY[dec], "p")
    kpi(k[1], "Probability of default", pct(p), f"average borrower: {pct(base)} · limit {pct(P['pd_cap'], 0)}", "b")
    kpi(k[2], "Expected bank profit", usd(e["profit"]), f"interest {usd(e['income'])} − loss {usd(e['loss'])} − setup {usd(P['setup'])}")
    kpi(k[3], "Cash flow coverage (DSCR)", f"{e['dscr']:.2f}x", f"monthly payment {usd(e['pay'])}")
    st.write(""); a_, b_ = st.columns([1, 1.15])
    with a_.container(key="card_checks"):
        title("Approval checks", "All five must pass for the request to be approved as is")
        g, r = float(max_guarantee(req["amount"])), float(max_rate(req["amount"], P["prime"]))
        val = [(pct(p), f"≤ {pct(P['pd_cap'], 0)}"), (f"{e['dscr']:.2f}x", f"≥ {P['dscr']:.2f}x"), (pct(e["margin"]), f"≥ {pct(P['target'])} a year"), (pct(req["g"], 0), f"≤ {pct(g, 0)}"), (pct(req["rate"], 2), f"≤ {pct(r, 2)}")]
        table(pd.DataFrame([(n, x, t, badge("Pass" if o else "Fail")) for (n, o), (x, t) in zip(e["ok"].items(), val)], columns=["Check", "Value", "Required", "Result"]), ["Value", "Required"])
        if dec == "Counteroffer": st.write(""); st.page_link(PAGES[2], label="See terms that would pass", icon=":material/arrow_forward:")
        elif dec == "Decline": st.info("The default probability is above the policy limit, so no counteroffer is made." if p > P["pd_cap"] else "Cash flow or margin is too low for any combination of terms within the limits.")
    with b_.container(key="card_shap"):
        title("Why this default probability", "How each factor moves risk against a typical borrower in the same year")
        sh = pd.Series(MODEL.predict(X, pred_contrib=True)[0][:-1], index=[LABELS[f] for f in FEATURES]); sh = sh.loc[sh.abs().sort_values().index[-8:]]
        chart(go.Figure(go.Bar(x=sh, y=sh.index, orientation="h", marker_color=[DANGER if x > 0 else MINT for x in sh], hovertemplate="%{y}: %{x:+.2f}<extra></extra>")), 300, x="← lowers risk     raises risk →")

# ── 3. Restructuring Lab ──────────────────
def lab():
    header("Restructuring Lab", "Find terms the bank can approve and the borrower can repay")
    econ_picker(st.columns([1, 2])[0]); X, s, p, req, e, offers, dec = evaluate(ss.app); line = ss.app["line"] == "Yes"
    if dec == "Approve": st.success("This request already passes every check. You can still test other terms below.")
    elif dec == "Decline": st.warning("No counteroffer passes. " + ("The default probability is above the policy limit." if p > P["pd_cap"] else "Cash flow or margin is too low within the limits.") + " You can still test terms below.")
    rows = {"Original request": dict(**{k: req[k] for k in ["amount", "term", "rate", "g"]}, pay=e["pay"], dscr=e["dscr"], profit=e["profit"])}; rows.update({k: o.to_dict() for k, o in offers.items()})
    if offers:
        DESC = {"Closest to request": "Smallest overall change", "Lowest monthly payment": "Keeps the largest amount that passes", "Highest bank profit": "Best expected return for the bank"}
        for c, (n, o), t in zip(st.columns(3), offers.items(), ["b", "p", "b"]): kpi(c, n, f"{usd(o.pay)}<span style='font-size:14px;color:#A6B0BF'> / month</span>", f"{DESC[n]}<br>{usd(o.amount)} · {o.term:.0f} mo · {o.rate:.2%} · {o.g:.0%} guaranteed", t)
        st.write("")
        with st.container(key="card_offers"):
            title("Compare the offers", "Default probability stays the same. Better terms cut the loss and the payment burden, not the borrower's risk.")
            table(pd.DataFrame([(n, usd(o["amount"]), f"{o['term']:.0f} mo", pct(o["rate"], 2), pct(o["g"], 0), usd(o["pay"]), f"{o['dscr']:.2f}x", usd(o["profit"])) for n, o in rows.items()],
                columns=["Terms", "Amount", "Term", "Rate", "Guarantee", "Monthly payment", "DSCR", "Expected profit"]), ["Amount", "Term", "Rate", "Guarantee", "Monthly payment", "DSCR", "Expected profit"])
        st.write("")
    start = offers.get("Closest to request", pd.Series(req)); tag = f"{ss.get('ver', 0)}{ss.econ}{hash(tuple(P.values()))}"
    a_, b_ = st.columns([1, 1.25])
    with a_.container(key="card_sliders"):
        title("Design your own terms", "Move a slider to see the effect right away")
        A = st.slider("Amount ($)", int(req["amount"]*.5), int(req["amount"]), int(start.amount), max(int(req["amount"]*.01), 1), key="sA"+tag, format="$%d")
        T = st.slider("Term (months)", 12, 120, int(start.term), 1, key="sT"+tag); R = st.slider("Interest rate (%)", 5.0, 14.0, float(start.rate*100), .05, key="sR"+tag); G = st.slider("SBA guarantee (%)", 0, 85, int(round(start.g*100)), 1, key="sG"+tag)
        q = dict(amount=A, rate=R/100, term=T, g=G/100, cash=req["cash"]); x = check(q, p, float(lgd_of(A, line, META["lgd"])), P, META["timing"])
        ok = all(x["ok"].values()); bad = [n.lower() for n, o in x["ok"].items() if not o]
        html(f'<div class="cf cs" style="margin-top:10px">{badge("Pass" if ok else "Fail")} &nbsp; {"These terms pass every check." if ok else "Does not pass: " + ", ".join(bad) + "."}</div>')
        table(pd.DataFrame([("Monthly payment", usd(e["pay"]), usd(x["pay"])), ("DSCR", f"{e['dscr']:.2f}x", f"{x['dscr']:.2f}x"), ("Expected loss", usd(e["loss"]), usd(x["loss"])), ("Expected profit", usd(e["profit"]), usd(x["profit"])), ("Annual margin", pct(e["margin"]), pct(x["margin"]))], columns=["", "Request", "Your terms"]), ["Request", "Your terms"])
    with b_.container(key="card_map"):
        title("Approval map", f"Expected profit by term and guarantee, at {usd(A)} and {R:.2f}%. Blank cells fail a check.")
        TT, GG = list(range(24, 121, 12)), [i/100 for i in range(0, 86, 5)]; Z = []
        for gg in GG:
            row = []
            for t in TT:
                h = check(dict(q, term=t, g=gg), p, float(lgd_of(A, line, META["lgd"])), P, META["timing"]); row.append(h["profit"] if all(h["ok"].values()) else None)
            Z.append(row)
        f = go.Figure(go.Heatmap(x=TT, y=GG, z=Z, colorscale=[[0, "#24405F"], [1, "#8FBBEA"]], xgap=2, ygap=2, colorbar=dict(title="Profit", tickprefix="$", thickness=12), hovertemplate="%{x} months, %{y:.0%} guaranteed<br>Profit $%{z:,.0f}<extra></extra>"))
        f.add_trace(go.Scatter(x=[T], y=[G/100], mode="markers", marker=dict(size=15, color="rgba(0,0,0,0)", line=dict(color="#F1F4F8", width=3)), hoverinfo="skip")); f.update_layout(showlegend=False)
        f.update_xaxes(range=[16, 128], tickvals=TT); f.update_yaxes(range=[-.03, .88], tickformat=".0%")
        if all(v is None for r_ in Z for v in r_): st.info("No term and guarantee pass at this amount and rate. Try a smaller amount or a different rate.")
        chart(f, 440, x="Term (months)", y="SBA guarantee")
    st.write(""); rows["Your terms"] = dict(q, pay=x["pay"], dscr=x["dscr"], profit=x["profit"])
    body = "".join(f"<tr><td>{n}</td><td>{usd(o['amount'])}</td><td>{o['term']:.0f} months</td><td>{o['rate']:.2%}</td><td>{o['g']:.0%}</td><td>{usd(o['pay'])}</td><td>{o['dscr']:.2f}x</td><td>{usd(o['profit'])}</td></tr>" for n, o in rows.items())
    memo = f"""<!doctype html><meta charset="utf-8"><title>CORPFIN credit memo</title><style>body{{font:15px/1.6 Arial;max-width:860px;margin:40px auto;color:#1b2430}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ccd3dc;padding:8px;text-align:left}}</style>
<h1>Credit memo</h1><p>{dt.date.today():%B %d, %Y} · {SECTORS[ss.app['sector']]}, {ss.app['state']} · {ss.econ} scenario</p><p><b>Decision on the request:</b> {dec}. {WHY[dec]}.<br><b>Probability of default:</b> {pct(p)} (policy limit {pct(P['pd_cap'], 0)})</p>
<table><tr><th>Terms</th><th>Amount</th><th>Term</th><th>Rate</th><th>Guarantee</th><th>Monthly payment</th><th>DSCR</th><th>Expected profit</th></tr>{body}</table><p>Estimates from an educational prototype trained on 2001–2010 SBA loans. Profit relies on the policy assumptions set in the app. Not a lending decision.</p>"""
    st.download_button("Download credit memo", memo, "corpfin_credit_memo.html", "text/html", icon=":material/download:")

# ── 4. Stress Test ────────────────────────
def stress():
    header("Stress Test", "Does the decision survive a downturn?")
    X, s, p, req, e, offers, dec = evaluate(ss.app); line = ss.app["line"] == "Yes"; lg = float(lgd_of(req["amount"], line, META["lgd"]))
    best = offers.get("Closest to request"); out = []
    for n, b in sorted(META["base"].items(), key=lambda t: t[1]):
        q = float(to_pd(s, b, META["a"], META["b"])); r0 = check(req, q, lg, P, META["timing"])
        r1 = None if best is None else economics(best.amount, best.rate, best.term, best.g, q, float(lgd_of(best.amount, line, META["lgd"])), P, META["timing"])
        out.append((n, q, r0["profit"], None if r1 is None else r1["profit"]))
    O = pd.DataFrame(out, columns=["s", "pd", "p0", "p1"]); a_, b_ = st.columns(2)
    with a_.container(key="card_spd"):
        title("This borrower's default probability", f"Dashed line: policy limit of {pct(P['pd_cap'], 0)}")
        f = go.Figure(go.Bar(x=O.s, y=O.pd, marker_color=[DANGER if v > P["pd_cap"] else BLUE for v in O.pd], text=[pct(v) for v in O.pd], textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:.1%}<extra></extra>")); f.add_hline(y=P["pd_cap"], line_dash="dash", line_color=WARN); chart(f, 320, pct="y")
    with b_.container(key="card_spr"):
        title("Expected bank profit", "The original request against the closest counteroffer" if best is not None else f"The original request (no counteroffer under {ss.econ})")
        f = go.Figure(go.Bar(x=O.s, y=O.p0, name="Original request", marker_color=MUTED, hovertemplate="%{x}: $%{y:,.0f}<extra></extra>"))
        if best is not None: f.add_trace(go.Bar(x=O.s, y=O.p1, name="Counteroffer", marker_color=BLUE, hovertemplate="%{x}: $%{y:,.0f}<extra></extra>"))
        f.update_yaxes(tickprefix="$", tickformat=",.0f"); chart(f, 320)
    @st.cache_data
    def book(pol, a, b):
        P_ = dict(pol); res = {}
        for n, base in sorted(META["base"].items(), key=lambda t: t[1]):
            pd_ = to_pd(PORT.score, base, a, b).values; r = []
            for am, g0, l, q in zip(PORT.amount, PORT.g, PORT.lgd, pd_):
                m0 = economics(am, P_["prime"]+.0275, 84, g0, q, l, P_, META["timing"])["margin"]; m1 = economics(am, float(max_rate(am, P_["prime"])), 84, max(g0, float(max_guarantee(am))), q, l, P_, META["timing"])["margin"]
                r.append("Decline" if q > P_["pd_cap"] else "Approve" if m0 >= P_["target"] else "Counteroffer" if m1 >= P_["target"] else "Decline")
            res[n] = pd.Series(r).value_counts(normalize=True)
        return pd.DataFrame(res).reindex(["Approve", "Counteroffer", "Decline"]).fillna(0)
    B = book(tuple(P.items()), META["a"], META["b"]); st.write("")
    with st.container(key="card_book"):
        title("Portfolio view: 600 past loans under today's policy", "Simulation. Assumes an 84-month term and prime + 2.75%. Cash flow is not in the data, so DSCR is not tested.")
        f = go.Figure([go.Bar(y=B.columns, x=B.loc[k], name=k, orientation="h", marker_color=TONE[k], text=[pct(v, 0) if v > .04 else "" for v in B.loc[k]], textfont_color="#11151F", hovertemplate=k+" %{x:.1%}<extra></extra>") for k in B.index]); f.update_layout(barmode="stack", legend_traceorder="normal"); chart(f, 290, pct="x")

# ── 5. Model & Assumptions ────────────────
def model():
    header("Model & Assumptions", "How well the model works, where it falls short, and the policy you can change")
    M = pd.DataFrame(META["metrics"]).T; a_, b_ = st.columns([1.25, 1])
    with a_.container(key="card_metrics"):
        title("Model comparison", f"{META['n_test']:,} loans held out from training. Within-year AUC removes the effect of the economy.")
        table(M[["AUC", "Within-year AUC", "KS", "Brier", "Accuracy"]].map(lambda v: f"{v:.3f}").reset_index(names="Model"), ["AUC", "Within-year AUC", "KS", "Brier", "Accuracy"])
        html(f'<div class="cf cs" style="margin-top:14px;line-height:1.6">The last row looks best but is unusable. The loan term in this dataset appears to be overwritten when a loan defaults: {META["term12"][0]:.0%} of repaid loans have a term in whole years, against {META["term12"][1]:.0%} of defaulted loans. CORPFIN leaves it out.</div>')
    with b_.container(key="card_calib"):
        title("Can the probabilities be trusted?", "Closer to the dashed line is better")
        q = np.array(META["calib"]); f = go.Figure([go.Scatter(x=[0, .75], y=[0, .75], mode="lines", line=dict(color=MUTED, dash="dash"), hoverinfo="skip"), go.Scatter(x=q[:, 0], y=q[:, 1], mode="lines+markers", line=dict(color=BLUE, width=2.5), hovertemplate="Predicted %{x:.1%}<br>Actual %{y:.1%}<extra></extra>")])
        f.update_layout(showlegend=False); f.update_xaxes(tickformat=".0%"); f.update_yaxes(tickformat=".0%"); chart(f, 270, x="Predicted default probability", y="Actual default rate")
    st.write("")
    with st.container(key="card_policy"):
        title("Lending policy", "These are assumptions, not values from the data. Changes apply to every page.")
        with st.form("policy", border=False):
            c = st.columns(4); n = {}
            n["prime"] = c[0].number_input("Prime rate (%)", 0.0, 12.0, P["prime"]*100, .25)/100; n["fund"] = c[1].number_input("Funding cost (%)", 0.0, 10.0, P["fund"]*100, .25)/100
            n["opex"] = c[2].number_input("Servicing cost (% a year)", 0.0, 5.0, P["opex"]*100, .25)/100; n["setup"] = c[3].number_input("Setup cost per loan ($)", 0, 20_000, int(P["setup"]), 100)
            c = st.columns(4); n["target"] = c[0].number_input("Minimum margin (% a year)", 0.0, 5.0, P["target"]*100, .25)/100; n["dscr"] = c[1].number_input("Minimum DSCR", 1.0, 2.0, P["dscr"], .05); n["pd_cap"] = c[2].number_input("Maximum default probability (%)", 5.0, 80.0, P["pd_cap"]*100, 5.0)/100
            if st.form_submit_button("Apply policy", type="primary"): ss.pol = n; st.rerun()
    st.write("")
    with st.container(key="card_limits"):
        title("Limits to keep in mind")
        table(pd.DataFrame([("Approved loans only", "Rejected applicants are not in the data, so results may not hold for them."), ("No financial statements", "The data has no revenue, debt or credit score. Cash flow is entered by the user."),
            ("Terms do not change default risk", "A longer term may raise risk in practice. The data cannot measure this, so long terms look slightly better than they should."),
            ("Old loans, US only", f"Trained on 2001–2010. Trained on 2001–2005 alone, it ranked 2006–2010 loans with a yearly AUC of {min(META['oot'].values()):.2f} to {max(META['oot'].values()):.2f}."),
            ("Prototype", "Built for a course project. It supports a loan officer and does not replace one.")], columns=["Limit", "What it means"]))

PAGES = [st.Page(overview, title="Overview", icon=":material/dashboard:", default=True), st.Page(review, title="Application Review", icon=":material/fact_check:"), st.Page(lab, title="Restructuring Lab", icon=":material/tune:"),
         st.Page(stress, title="Stress Test", icon=":material/thunderstorm:"), st.Page(model, title="Model & Assumptions", icon=":material/insights:")]
st.navigation(PAGES).run()
