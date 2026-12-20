"""CORPFIN 디자인 시스템: 색상, 카드, 표, 차트. 디자인을 고칠 때는 이 파일만 바꾸면 됩니다."""
import streamlit as st, plotly.graph_objects as go

# ── 1. 색상 ──────────────────────────────
BG, BG2, SIDE, CARD, LINE = "#11151F", "#191F2B", "#171D28", "#202938", "#39475A"
BLUE, PURPLE, MINT, WARN, DANGER = "#729BCB", "#9B83D5", "#4FA88B", "#D5A65C", "#D56F78"
TEXT, SUB, MUTED = "#F1F4F8", "#A6B0BF", "#748195"
SOFT = "#C9D1DC"            # 라벨·표 본문처럼 자주 읽는 보조 글자 (SUB보다 밝게, 가독성 확보)
TONE = {"Approve": MINT, "Counteroffer": WARN, "Decline": DANGER, "Low": MINT, "Medium": WARN, "High": DANGER, "Pass": MINT, "Fail": DANGER}

CSS = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
:root {{--f:'Inter','Pretendard','Noto Sans KR',-apple-system,sans-serif}}
.stApp, .stApp * {{font-family:var(--f)}}
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded {{font-family:'Material Symbols Rounded' !important}}

/* 배경: 단색 위에 아주 옅은 빛 두 곳만 */
.stApp {{background:radial-gradient(900px 520px at 90% -10%,rgba(114,155,203,.09),transparent 70%),radial-gradient(700px 480px at 25% 110%,rgba(155,131,213,.07),transparent 70%),{BG}; color:{TEXT}}}
header[data-testid="stHeader"] {{background:transparent}}
#MainMenu, footer, [data-testid="stSidebarCollapseButton"], [data-testid="stDecoration"] {{display:none}}
.block-container {{max-width:1440px; padding:2.6rem 2.8rem 4rem}}
.stApp p, .stApp li, .stApp span, .stMarkdown {{color:{TEXT}}}

/* 사이드바 */
[data-testid="stSidebar"] {{background:{SIDE}; border-right:1px solid #2A3444; min-width:268px; max-width:268px}}
[data-testid="stSidebarNav"] {{position:relative}}
[data-testid="stSidebarNav"]::before {{content:"CORPFIN"; display:block; font:700 23px var(--f); letter-spacing:.12em; color:{TEXT}; padding:6px 14px 0}}
[data-testid="stSidebarNav"]::after {{content:"Loan Restructuring Studio"; position:absolute; top:38px; left:14px; font:500 12px var(--f); letter-spacing:.02em; color:{SUB}}}
[data-testid="stSidebarNavItems"] {{padding-top:44px}}
[data-testid="stSidebarNavLink"] {{border-radius:10px; padding:10px 12px; margin:3px 0; border:1px solid transparent; transition:background .15s}}
[data-testid="stSidebarNavLink"] span {{color:{SOFT}; font-size:14px}}
[data-testid="stSidebarNavLink"]:hover {{background:#1F2735}}
[data-testid="stSidebarNavLink"][aria-current="page"] {{background:linear-gradient(90deg,rgba(114,155,203,.24),rgba(114,155,203,.06)); border-color:rgba(114,155,203,.5); box-shadow:0 0 14px rgba(114,155,203,.14)}}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{color:{TEXT}; font-weight:600}}

/* 카드: key가 card로 시작하는 컨테이너 (반투명 패널) */
[class*="st-key-card"] {{background:rgba(32,41,56,.74); backdrop-filter:blur(6px); border:1px solid {LINE}; border-radius:12px; padding:20px 22px; box-shadow:0 4px 18px rgba(0,0,0,.16)}}

/* KPI 카드: 일반 / 블루(b) / 퍼플(p) */
.kpi {{background:rgba(32,41,56,.8); border:1px solid {LINE}; border-radius:12px; padding:18px 20px; min-height:150px}}
.kpi.b {{background:linear-gradient(135deg,{CARD} 45%,rgba(114,155,203,.24)); border-color:rgba(114,155,203,.55); box-shadow:0 0 18px rgba(114,155,203,.10)}}
.kpi.p {{background:linear-gradient(135deg,{CARD} 45%,rgba(155,131,213,.22)); border-color:rgba(155,131,213,.5); box-shadow:0 0 18px rgba(155,131,213,.09)}}
.kpi .t {{font-size:13px; color:{SOFT}; font-weight:500; letter-spacing:.01em}}
.kpi .v {{font-size:32px; font-weight:600; color:{TEXT}; margin:8px 0 6px; line-height:1.2; font-variant-numeric:tabular-nums}}
.kpi .s {{font-size:12.5px; color:{SUB}; line-height:1.5}}

/* 제목 위계: 페이지 > 카드 > 보조 설명 */
.pt {{font-size:28px; font-weight:600; color:{TEXT}; letter-spacing:-.01em}}
.ps {{font-size:14.5px; color:{SUB}; margin:6px 0 24px}}
.ct {{font-size:16px; font-weight:600; color:{TEXT}}}
.cs {{font-size:13px; color:{SUB}; margin:4px 0 10px; line-height:1.55}}

/* 표, 배지 */
.tb {{width:100%; border-collapse:collapse; font-size:13.5px; font-variant-numeric:tabular-nums}}
.tb th {{text-align:left; color:{SUB}; font-weight:500; font-size:12.5px; padding:9px 10px; border:0; border-bottom:1px solid {LINE}}}
.tb td {{color:{TEXT}; padding:10px; border:0; border-bottom:1px solid rgba(57,71,90,.5)}}
.tb tbody tr:hover {{background:rgba(114,155,203,.08)}}
.tb th.n, .tb td.n {{text-align:right}}
.bd {{padding:3px 10px; border-radius:6px; font-size:12px; font-weight:600; white-space:nowrap}}

/* Streamlit 입력 요소: 라벨과 값이 잘 보이도록 */
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label {{color:{SOFT} !important; font-size:13.5px !important; font-weight:500}}
[data-baseweb="select"]>div, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stNumberInputContainer"] {{background:{BG2} !important; border-color:{LINE} !important; border-radius:10px !important}}
[data-baseweb="select"] div, [data-baseweb="select"] span, .stApp input {{color:{TEXT} !important; -webkit-text-fill-color:{TEXT}}}
[data-baseweb="select"] svg {{color:{SUB}}}
[data-baseweb="select"]>div:focus-within, [data-baseweb="input"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within {{border-color:{BLUE} !important; box-shadow:0 0 0 2px rgba(114,155,203,.22)}}
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"] {{color:{SOFT}}}
/* 드롭다운 목록 */
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{background:{CARD} !important; border:1px solid {LINE}; border-radius:10px}}
[data-baseweb="popover"] li {{color:{TEXT} !important; background:transparent}}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] {{background:rgba(114,155,203,.16) !important}}
/* 슬라이더 */
[data-testid="stSliderThumbValue"] {{color:{TEXT} !important; font-weight:600; font-variant-numeric:tabular-nums}}
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{color:{SUB} !important}}
[data-testid="stSlider"] [role="slider"] {{background:{BLUE}; box-shadow:0 0 0 4px rgba(114,155,203,.18)}}
/* 펼침 상자 */
[data-testid="stExpander"] details {{background:rgba(32,41,56,.55); border:1px solid {LINE}; border-radius:12px}}
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary svg {{color:{TEXT} !important; font-weight:500}}
[data-testid="stExpander"] summary:hover p {{color:{BLUE} !important}}
/* 안내 상자 */
[data-testid="stAlert"] {{border-radius:10px}}
[data-testid="stAlert"] p, [data-testid="stAlert"] div {{color:{TEXT} !important}}
[data-testid="stAlertContainer"] {{border:1px solid {LINE}}}
/* 버튼, 링크 */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{border-radius:10px; border:1px solid {LINE}; background:{CARD}; color:{TEXT}; font-weight:500}}
.stButton button p, .stDownloadButton button p, .stFormSubmitButton button p {{color:{TEXT}}}
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover {{border-color:{BLUE}; color:{TEXT}}}
button[kind^="primary"] {{background:linear-gradient(180deg,#4A76A8,#3D6593) !important; border-color:{BLUE} !important; box-shadow:0 0 12px rgba(114,155,203,.18)}}
[data-testid="stPageLink"] a p, [data-testid="stPageLink"] a span {{color:{BLUE} !important; font-weight:500}}
/* 툴팁 */
[data-baseweb="tooltip"] div {{background:{CARD} !important; color:{TEXT} !important}}
/* 테마 설정(config.toml)이 없어도 항상 어두운 화면이 되도록 강제 */
.stApp label, .stApp label p, .stApp label span, [data-testid="stWidgetLabel"] * {{color:{SOFT} !important}}
[data-testid="stTooltipIcon"] *, [data-testid="stTooltipHoverTarget"] * {{color:{SUB} !important; stroke:{SUB} !important}}
[data-testid="stSelectbox"] div {{background-color:transparent !important}}
[data-testid="stSelectbox"] [data-baseweb="select"]>div {{background-color:{BG2} !important; border:1px solid {LINE} !important}}
[data-baseweb="select"]>div * {{background-color:transparent !important; color:{TEXT} !important}}
[data-testid="stSelectbox"] svg {{color:{SOFT} !important; opacity:1 !important}}
[data-testid="stSelectbox"] svg path:not([fill="none"]) {{fill:{SOFT} !important}}
.stApp input, .stApp textarea {{background-color:{BG2} !important; color:{TEXT} !important; -webkit-text-fill-color:{TEXT} !important; caret-color:{TEXT}}}
[data-testid="stNumberInputContainer"] button {{background:{BG2} !important; color:{SOFT} !important}}
[data-testid="stNumberInputContainer"] button:hover {{background:#26304A !important; color:{TEXT} !important}}
[data-baseweb="popover"] *, [data-baseweb="menu"] * {{color:{TEXT} !important}}
[data-baseweb="popover"] > div, [data-baseweb="popover"] ul {{background-color:{CARD} !important}}
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * {{color:{TEXT} !important}}
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{color:{SUB} !important}}
[data-testid="stExpander"] details > div {{background:transparent !important}}
[data-testid="stAlertContainer"] {{background:rgba(32,41,56,.9) !important}}
[data-testid="stForm"] {{border:0 !important; background:transparent !important}}
</style>"""

# ── 2. 화면 부품 ─────────────────────────
html = lambda s: st.markdown(s, unsafe_allow_html=True)
def header(title, sub): html(f'<div class="cf pt">{title}</div><div class="cf ps">{sub}</div>')
def title(t, s=""): html(f'<div class="cf ct">{t}</div><div class="cf cs">{s}</div>')
def kpi(col, t, v, s="", tone=""): col.markdown(f'<div class="cf kpi {tone}"><div class="t">{t}</div><div class="v">{v}</div><div class="s">{s}</div></div>', unsafe_allow_html=True)
def badge(t): c = TONE.get(t, BLUE); return f'<span class="bd" style="color:{c};background:{c}24;border:1px solid {c}66">{t}</span>'
def table(df, num=()):
    c = lambda k: ' class="n"' if k in num else ""
    head = "".join(f"<th{c(k)}>{k}</th>" for k in df.columns)
    body = "".join("<tr>" + "".join(f"<td{c(k)}>{v}</td>" for k, v in zip(df.columns, r)) + "</tr>" for r in df.values)
    html(f'<table class="cf tb"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')

# ── 3. 차트: 투명 배경, 낮은 대비의 격자, 읽기 쉬운 축 글자 ──
def chart(fig, h=300, x="", y="", pct=None):
    fig.update_layout(template="plotly_dark", height=h, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Pretendard, sans-serif", color=SOFT, size=12.5), legend=dict(orientation="h", y=1.14, x=0, font=dict(color=TEXT)),
        hoverlabel=dict(bgcolor=CARD, bordercolor=LINE, font_color=TEXT), bargap=.4)
    fig.update_xaxes(title=dict(text=x, font=dict(color=SUB)), showgrid=False, zeroline=False, linecolor=LINE, tickfont=dict(color=SOFT), automargin=True)
    fig.update_yaxes(title=dict(text=y, font=dict(color=SUB)), gridcolor="rgba(116,129,149,.16)", zeroline=False, tickfont=dict(color=SOFT), ticklabelstandoff=8, automargin=True)
    fig.update_coloraxes(colorbar_tickfont_color=SOFT); fig.for_each_trace(lambda t: t.update(colorbar=dict(tickfont=dict(color=SOFT), title_font_color=SOFT)) if t.type == "heatmap" else None)
    if pct: fig.update_layout({f"{pct}axis_tickformat": ".1%"})
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})   # theme=None: Streamlit 기본 색이 축 글자를 덮어쓰지 않게
