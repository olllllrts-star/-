"""CORPFIN 계산 엔진: 부도확률 예측 → 손익 계산 → 조건 재설계"""
import numpy as np, pandas as pd

SECTORS = {"11":"Agriculture, forestry, fishing","21":"Mining, oil and gas","22":"Utilities","23":"Construction","31-33":"Manufacturing","42":"Wholesale trade",
    "44-45":"Retail trade","48-49":"Transportation and warehousing","51":"Information","52":"Finance and insurance","53":"Real estate and leasing",
    "54":"Professional and technical services","55":"Management of companies","56":"Administrative and support services","61":"Educational services",
    "62":"Health care and social assistance","71":"Arts and recreation","72":"Accommodation and food","81":"Other services","92":"Public administration"}
GROUP = {"31":"31-33","32":"31-33","33":"31-33","44":"44-45","45":"44-45","48":"48-49","49":"48-49"}
def sector_of(naics):                                       # NAICS 앞 두 자리 → 업종 그룹
    return naics.astype(str).str[:2].replace(GROUP)
FEATURES = ["amt", "ape", "emp", "new", "fran", "line", "same", "urban", "sector", "state"]
LABELS = {"amt":"Requested amount","ape":"Loan per employee","emp":"Employees","new":"New business","fran":"Franchise","line":"Revolving credit line",
          "same":"In-state lender","urban":"Urban / rural","sector":"Sector","state":"State"}
SIZE_BINS = [0, 25e3, 50e3, 150e3, 350e3, np.inf]
MAX_TERM = 120                                             # 운전자금 대출의 최장 만기(개월)

def build_X(df, cats):
    """정리된 신청 정보 → 모델 입력값. 노트북(학습)과 앱(예측)이 같은 함수를 씁니다."""
    X = pd.DataFrame(index=df.index)
    X["amt"] = np.log(df.amount); X["emp"] = np.log1p(df.employees); X["ape"] = X.amt - X.emp
    for a, b in [("new","is_new"), ("fran","franchise"), ("same","same_state")]: X[a] = df[b].astype(float)
    for a, b in [("line","line"), ("urban","urban"), ("sector","sector"), ("state","state")]: X[a] = pd.Categorical(df[b].astype(str), categories=cats[a])
    return X[FEATURES]

logit = lambda p: np.log(p / (1 - p))
sigmoid = lambda z: 1 / (1 + np.exp(-z))
def to_pd(score, base, a, b):
    """모델 점수(기업 요인) + 경기(base = 그 시기의 평균 부도율) → 부도확률"""
    return sigmoid(b + a * (score + logit(base)))

# ── 제도상 한도 (SBA 7(a) 기준) ───────────────────────
def max_guarantee(amount): return np.where(np.asarray(amount) <= 150_000, .85, .75)
def max_rate(amount, prime):
    a = np.asarray(amount); return prime + np.select([a <= 50_000, a <= 250_000, a <= 350_000], [.065, .060, .045], .030)
def lgd_of(amount, line, table):
    """부도 시 손실률: 과거 부도 대출의 (상각금액 ÷ 승인금액) 평균"""
    return np.asarray(table["line" if line else "term"])[np.clip(np.searchsorted(SIZE_BINS, amount, side="left") - 1, 0, 4)]

# ── 손익 계산 ───────────────────────────────────────
def payment(amount, rate, term):
    r = np.asarray(rate) / 12; return amount * r / (1 - (1 + r) ** -np.asarray(term, float))
def dscr(cash, amount, rate, term):
    """DSCR = 연간 영업현금흐름 ÷ 연간 원리금. 1.25면 갚을 돈보다 25% 더 번다는 뜻"""
    return cash / (12 * payment(amount, rate, term))
def balance_years(rate, term, pd_, timing):
    """대출 $1당 '평균잔액 × 기간(년)'. 중간에 부도난 대출은 이자를 못 낸다고 보고 빼 줍니다."""
    t = np.arange(term); r = rate / 12
    bal = ((1 + r) ** term - (1 + r) ** t) / ((1 + r) ** term - 1)
    F = np.asarray(timing)[:term]; alive = 1 - pd_ * F / F[-1]
    return float((bal * alive).sum() / 12)
def economics(amount, rate, term, g, pd_, lgd, P, timing):
    by = balance_years(rate, int(term), pd_, timing) * amount
    inc = (rate - P["fund"] - P["opex"]) * by; loss = pd_ * lgd * (1 - g) * amount
    prof = inc - loss - P["setup"]
    return dict(income=inc, loss=loss, profit=prof, margin=prof / by)   # margin = 평균잔액 대비 연 이익률

# ── 심사와 재설계 ─────────────────────────────────────
def check(req, pd_, lgd, P, timing):
    e = economics(req["amount"], req["rate"], req["term"], req["g"], pd_, lgd, P, timing)
    d = float(dscr(req["cash"], req["amount"], req["rate"], req["term"]))
    e.update(dscr=d, pay=float(payment(req["amount"], req["rate"], req["term"])))
    e["ok"] = {"Default probability": pd_ <= P["pd_cap"], "Repayment capacity": d >= P["dscr"], "Profitability": e["margin"] >= P["target"],
               "Guarantee limit": req["g"] <= float(max_guarantee(req["amount"])) + 1e-9, "Rate cap": req["rate"] <= float(max_rate(req["amount"], P["prime"])) + 1e-9}
    return e

def grid(req, pd_, line, P, timing, table, min_amt=.5):
    """가능한 조건 조합(금액×기간×금리×보증)을 모두 만들어 한꺼번에 채점"""
    A = np.unique(np.round(req["amount"] * np.arange(min_amt, 1.001, .05), -2)); A = A[A > 0]
    if min_amt * req["amount"] <= 150_000 < req["amount"]: A = np.unique(np.append(A, 150_000))       # 보증 85% 경계
    A = np.unique(np.append(A, req["amount"]))
    T = np.unique([req["term"], *range((req["term"] // 12 + 1) * 12, MAX_TERM + 1, 12)]).astype(int)
    R = np.unique(np.round(np.append(np.arange(req["rate"], max(float(max_rate(A.min(), P["prime"])), req["rate"]) + 1e-9, .0025), req["rate"]), 5))
    G = np.unique(np.round([req["g"], *np.arange(req["g"], .8501, .05), .75, .85], 4)); G = G[G >= min(req["g"], .85) - 1e-9]
    by = pd.DataFrame([(r, t, balance_years(r, t, pd_, timing)) for r in R for t in T], columns=["rate", "term", "by"])
    a = pd.DataFrame({"amount": A}); a["lgd"] = [float(lgd_of(x, line, table)) for x in A]
    q = a.merge(pd.DataFrame({"g": G}), how="cross").merge(by, how="cross")
    q = q[(q.g <= max_guarantee(q.amount) + 1e-9) & (q.rate <= max_rate(q.amount, P["prime"]) + 1e-9)].copy()
    q["by"] *= q.amount; q["pay"] = payment(q.amount, q.rate, q.term); q["dscr"] = req["cash"] / (12 * q.pay)
    q["loss"] = pd_ * q.lgd * (1 - q.g) * q.amount
    q["profit"] = (q.rate - P["fund"] - P["opex"]) * q.by - q.loss - P["setup"]; q["margin"] = q.profit / q.by
    q["change"] = (1 - q.amount / req["amount"]) * 10 + (q.term - req["term"]) / 24 + (q.rate - req["rate"]) * 100 + (q.g - req["g"]) * 5
    q["ok"] = (q.dscr >= P["dscr"]) & (q.margin >= P["target"])
    return q.reset_index(drop=True)

def redesign(req, pd_, line, P, timing, table):
    """역제안 3가지. 부도확률 상한을 넘으면 조건을 바꿔도 제안하지 않습니다."""
    if pd_ > P["pd_cap"]: return {}
    q = grid(req, pd_, line, P, timing, table); f = q[q.ok]
    if f.empty: return {}
    top = f[f.amount == f.amount.max()]
    return {"Closest to request": f.loc[f.change.idxmin()], "Lowest monthly payment": top.loc[top.pay.idxmin()], "Highest bank profit": f.loc[f.profit.idxmax()]}
