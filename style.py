import streamlit as st, plotly.graph_objects as go
BLUE, PURPLE, MINT, WARN, DANGER = "#729BCB", "#9B83D5", "#4FA88B", "#D5A65C", "#D56F78"
TEXT, SUB, MUTED = "#F1F4F8", "#A6B0BF", "#748195"
TONE = {"Approve": MINT, "Counteroffer": WARN, "Decline": DANGER, "Low": MINT, "Medium": WARN, "High": DANGER, "Pass": MINT, "Fail": DANGER}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+KR:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp button, .stApp li, .stApp h1, .stApp h2, .stApp h3, .cf {font-family:'Inter','Noto Sans KR',sans-serif}
.stApp {background:radial-gradient(900px 520px at 88% -8%,rgba(114,155,203,.13),transparent 70%),radial-gradient(760px 520px at 30% 108%,rgba(155,131,213,.10),transparent 70%),#11151F}
header[data-testid="stHeader"] {background:transparent} #MainMenu, footer, [data-testid="stSidebarCollapseButton"], [data-testid="stDecoration"] {display:none}
.block-container {max-width:1440px; padding:2.6rem 2.6rem 4rem}
/* 사이드바 */
[data-testid="stSidebar"] {background:#171D28; border-right:1px solid #2A3444; min-width:268px; max-width:268px}
[data-testid="stSidebarNav"]::before {content:"CORPFIN"; display:block; font:700 23px 'Inter'; letter-spacing:.09em; color:#F1F4F8; padding:4px 14px 0}
[data-testid="stSidebarNav"]::after {content:"Loan Restructuring Studio"; position:absolute; top:33px; left:14px; font:400 12px 'Inter',sans-serif; color:#748195}
[data-testid="stSidebarNav"] {position:relative} [data-testid="stSidebarNavItems"] {padding-top:40px}
[data-testid="stSidebarNavLink"] {border-radius:10px; padding:10px 12px; margin:3px 0; border:1px solid transparent}
[data-testid="stSidebarNavLink"] span {color:#A6B0BF; font-size:14px} [data-testid="stSidebarNavLink"]:hover {background:#1E2735}
[data-testid="stSidebarNavLink"][aria-current="page"] {background:linear-gradient(90deg,rgba(114,155,203,.26),rgba(114,155,203,.08)); border-color:rgba(114,155,203,.45); box-shadow:0 0 16px rgba(114,155,203,.14)}
[data-testid="stSidebarNavLink"][aria-current="page"] span {color:#F1F4F8; font-weight:600}
/* 카드: key가 card로 시작하는 컨테이너 */
[class*="st-key-card"] {background:rgba(32,41,56,.78); border:1px solid #39475A; border-radius:12px; padding:20px 22px; box-shadow:0 6px 20px rgba(0,0,0,.16)}
.kpi {background:rgba(32,41,56,.82); border:1px solid #39475A; border-radius:12px; padding:18px 20px; min-height:150px}
.kpi.b {background:linear-gradient(135deg,#202938 45%,rgba(114,155,203,.26)); border-color:rgba(114,155,203,.5); box-shadow:0 0 20px rgba(114,155,203,.10)}
.kpi.p {background:linear-gradient(135deg,#202938 45%,rgba(155,131,213,.24)); border-color:rgba(155,131,213,.45); box-shadow:0 0 20px rgba(155,131,213,.09)}
.kpi .t {font-size:13px; color:#A6B0BF; font-weight:500} .kpi .v {font-size:32px; font-weight:600; color:#F1F4F8; margin:8px 0 4px; line-height:1.2; font-variant-numeric:tabular-nums} .kpi .s {font-size:12px; color:#8B97A9}
.pt {font-size:28px; font-weight:600; color:#F1F4F8} .ps {font-size:14px; color:#A6B0BF; margin:4px 0 22px}
.ct {font-size:16px; font-weight:600; color:#F1F4F8} .cs {font-size:12.5px; color:#8B97A9; margin:3px 0 8px}
/* 표, 배지 */
.tb {width:100%; border-collapse:collapse; font-size:13.5px; font-variant-numeric:tabular-nums}
.tb th {text-align:left; color:#8B97A9; font-weight:500; font-size:12px; padding:9px 10px; border:0; border-bottom:1px solid #39475A}
.tb td {color:#F1F4F8; padding:10px; border:0; border-bottom:1px solid rgba(57,71,90,.45)} .tb tbody tr:hover {background:rgba(114,155,203,.08)}
.tb th.n, .tb td.n {text-align:right} .bd {padding:3px 10px; border-radius:6px; font-size:12px; font-weight:600; white-space:nowrap}
/* 버튼, 입력 */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {border-radius:10px; border:1px solid #39475A; background:#202938; color:#F1F4F8}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover {border-color:#729BCB; color:#F1F4F8}
button[kind^="primary"] {background:#3F6797 !important; border-color:#729BCB !important}
[data-baseweb="select"]>div, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stNumberInputContainer"] {background:#191F2B !important; border-color:#39475A !important; border-radius:10px !important}
[data-baseweb="select"]>div:focus-within, [data-baseweb="input"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within {border-color:#729BCB !important; box-shadow:0 0 0 2px rgba(114,155,203,.2)}
</style>"""

html = lambda s: st.markdown(s, unsafe_allow_html=True)
def header(title, sub): html(f'<div class="cf pt">{title}</div><div class="cf ps">{sub}</div>')
def title(t, s=""): html(f'<div class="cf ct">{t}</div><div class="cf cs">{s}</div>')
def kpi(col, t, v, s="", tone=""): col.markdown(f'<div class="cf kpi {tone}"><div class="t">{t}</div><div class="v">{v}</div><div class="s">{s}</div></div>', unsafe_allow_html=True)
def badge(t): c = TONE.get(t, BLUE); return f'<span class="bd" style="color:{c};background:{c}22;border:1px solid {c}55">{t}</span>'
def table(df, num=()):
    c = lambda k: ' class="n"' if k in num else ""
    head = "".join(f"<th{c(k)}>{k}</th>" for k in df.columns)
    body = "".join("<tr>" + "".join(f"<td{c(k)}>{v}</td>" for k, v in zip(df.columns, r)) + "</tr>" for r in df.values)
    html(f'<table class="cf tb"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
def chart(fig, h=300, x="", y="", pct=None):
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Noto Sans KR, sans-serif", color=SUB, size=12), legend=dict(orientation="h", y=1.14, x=0),
        hoverlabel=dict(bgcolor="#202938", bordercolor="#39475A", font_color=TEXT), bargap=.4)
    fig.update_xaxes(title=x, showgrid=False, zeroline=False, linecolor="#39475A", automargin=True)
    fig.update_yaxes(title=y, gridcolor="rgba(116,129,149,.16)", zeroline=False, automargin=True)
    if "scatterpolar" in {t.type for t in fig.data}: fig.update_layout(margin=dict(l=56, r=56, t=40, b=30))
    if pct: fig.update_layout({f"{pct}axis_tickformat": ".1%"})
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
