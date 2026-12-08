"""Audit screen from SEC XBRL financial data (companyfacts API), for companies listed on US exchanges.

For each company with a NASDAQ / NYSE ticker in the Atlas it reads the structured financial statements the company
filed with the SEC (10-K, 10-Q, 20-F, 40-F), then computes the checks described on the Learn page:
revenue growth, gross and operating margin, cash conversion (operating cash flow / net income), the accruals ratio,
days sales outstanding and its change, the Altman Z'' score (book-equity version) and the Beneish M-score.
Output: data/fundamentals.json. Requires SEC_USER_AGENT (name and contact email, as SEC requires).
"""
import datetime as dt, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, DATA, http_get, iso, now_utc

UA = os.environ.get('SEC_USER_AGENT', '').strip()
OUT = DATA / 'fundamentals.json'
US_EX = ('NASDAQ', 'NYSE', 'NYSE American', 'NYSEARCA', 'AMEX')

TAGS = {  # first tag found wins, us-gaap then ifrs-full
    'revenue': ['RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'SalesRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'Revenue'],
    'cogs': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold', 'CostOfSales'],
    'op_income': ['OperatingIncomeLoss', 'ProfitLossFromOperatingActivities'],
    'net_income': ['NetIncomeLoss', 'ProfitLoss', 'ProfitLossAttributableToOwnersOfParent'],
    'cfo': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations', 'CashFlowsFromUsedInOperatingActivities'],
    'sga': ['SellingGeneralAndAdministrativeExpense', 'SellingGeneralAndAdministrativeExpenses'],
    'dep': ['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization', 'Depreciation', 'DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss'],
    'receivables': ['AccountsReceivableNetCurrent', 'ReceivablesNetCurrent', 'TradeAndOtherCurrentReceivables', 'CurrentTradeReceivables'],
    'assets': ['Assets'],
    'current_assets': ['AssetsCurrent', 'CurrentAssets'],
    'current_liab': ['LiabilitiesCurrent', 'CurrentLiabilities'],
    'liabilities': ['Liabilities'],
    'equity': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest', 'Equity', 'EquityAttributableToOwnersOfParent'],
    'retained': ['RetainedEarningsAccumulatedDeficit', 'RetainedEarnings'],
    'ppe': ['PropertyPlantAndEquipmentNet', 'PropertyPlantAndEquipment'],
    'ltd': ['LongTermDebtNoncurrent', 'LongTermDebt', 'NoncurrentPortionOfNoncurrentBorrowings', 'LongtermBorrowings'],
}
FLOW = {'revenue', 'cogs', 'op_income', 'net_income', 'cfo', 'sga', 'dep'}


def days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def series(facts, key):
    """Usable facts for every tag of a concept, each marked with its tag's rank (0 = preferred).
    Companies switch tags over the years (NVIDIA moved from Revenues to the ASC 606 tag), so all are kept
    and the preferred tag wins only where two tags report the same period."""
    out = []
    for ns in ('us-gaap', 'ifrs-full'):
        for rank, tag in enumerate(TAGS[key]):
            t = facts.get(ns, {}).get(tag)
            if not t:
                continue
            units = t.get('units', {})
            cur = 'USD' if units.get('USD') else next((u for u in units if re.fullmatch(r'[A-Z]{3}', u)), None)
            if not cur:
                continue
            out += [dict(v, _cur=cur, _tag=tag, _rank=rank) for v in units[cur] if v.get('form') in ('10-K', '10-K/A', '10-Q', '20-F', '20-F/A', '40-F', '6-K')]
        if out:
            break
    return out


def annual(facts):
    """Values per fiscal-year end for the latest two fiscal years from annual reports."""
    out = {}
    for k in TAGS:
        for v in series(facts, k):
            if v['form'] not in ('10-K', '10-K/A', '20-F', '20-F/A', '40-F'):
                continue
            if k in FLOW:
                if not v.get('start') or not (330 <= days(v['start'], v['end']) <= 400):
                    continue
            cand = (-v['_rank'], v['filed'], v['val'], v['_cur'], v.get('accn'))
            prev = out.setdefault(v['end'], {}).get(k)
            if prev is None or cand[:2] > prev[:2]:  # preferred tag first, then the latest filing (restatements)
                out[v['end']][k] = cand
    ends = sorted(e for e in out if 'revenue' in out[e] or 'net_income' in out[e])
    return [(e, {k: x[2] for k, x in out[e].items()}, next(iter(out[e].values()))[3], max(x[4] or '' for x in out[e].values())) for e in ends[-2:]]


def latest_quarter(facts):
    q = {}
    for v in series(facts, 'revenue'):
        if v.get('start') and 80 <= days(v['start'], v['end']) <= 100:
            if v['end'] not in q or (-v['_rank'], v['filed']) > q[v['end']][2]:
                q[v['end']] = (v['val'], v['_cur'], (-v['_rank'], v['filed']))
    if not q:
        return None
    e = max(q)
    prior = [x for x in q if 350 <= days(x, e) <= 380]
    r = dict(end=e, revenue=q[e][0], currency=q[e][1])
    if prior and q[prior[0]][0]:
        r['yoy'] = q[e][0] / q[prior[0]][0] - 1
    return r


def g(d, k):
    return d.get(k)


def checks(fy):
    (e1, a, cur, accn), prev = fy[-1], (fy[0] if len(fy) == 2 else None)
    b = prev[1] if prev else {}
    m, flags = dict(fy_end=e1, currency=cur, accn=accn), []
    rev, ni, cfo, ta = g(a, 'revenue'), g(a, 'net_income'), g(a, 'cfo'), g(a, 'assets')
    m['revenue'] = rev
    m['net_income'] = ni
    m['cfo'] = cfo
    if rev and g(b, 'revenue'):
        m['rev_growth'] = rev / b['revenue'] - 1
        if m['rev_growth'] < -0.2:
            flags.append(['Revenue fell more than 20% year over year', 'l-fin'])
    if rev and g(a, 'cogs') is not None:
        m['gross_margin'] = 1 - a['cogs'] / rev
    if rev and g(a, 'op_income') is not None:
        m['op_margin'] = a['op_income'] / rev
    if ni and cfo is not None and ni > 0:
        m['cash_conversion'] = cfo / ni
        if m['cash_conversion'] < 0.5:
            flags.append(['Operating cash flow below half of net income', 'l-red'])
    if ni is not None and cfo is not None and ta:
        avg = (ta + b['assets']) / 2 if g(b, 'assets') else ta
        m['accruals'] = (ni - cfo) / avg
        if m['accruals'] > 0.10:
            flags.append(['High accruals: profit well ahead of cash (above 10% of assets)', 'l-red'])
    if rev and g(a, 'receivables') is not None:
        m['dso'] = a['receivables'] / rev * 365
        if g(b, 'receivables') is not None and g(b, 'revenue'):
            m['dso_prev'] = b['receivables'] / b['revenue'] * 365
            if m['dso_prev'] and m['dso'] / m['dso_prev'] > 1.2 and m['dso'] > 45:
                flags.append(['Days sales outstanding up more than 20%', 'l-fin'])
    # Altman Z'' (book equity version, for non-manufacturers and emerging-market firms)
    ca, cl, re_, ebit, eq = g(a, 'current_assets'), g(a, 'current_liab'), g(a, 'retained'), g(a, 'op_income'), g(a, 'equity')
    tl = g(a, 'liabilities') if g(a, 'liabilities') is not None else (ta - eq if ta is not None and eq is not None else None)
    if None not in (ca, cl, re_, ebit, eq, tl, ta) and ta and tl:
        z = 6.56 * (ca - cl) / ta + 3.26 * re_ / ta + 6.72 * ebit / ta + 1.05 * eq / tl
        m['z2'] = z
        m['z2_zone'] = 'safe' if z > 2.6 else 'grey' if z >= 1.1 else 'distress'
        if z < 1.1:
            flags.append(["Altman Z'' in the distress zone (below 1.1)", 'l-red'])
    # Beneish M-score (8 variables), needs two years
    try:
        if prev:
            rec1, rec0 = a['receivables'], b['receivables']
            s1, s0 = a['revenue'], b['revenue']
            gm1, gm0 = (s1 - a['cogs']) / s1, (s0 - b['cogs']) / s0
            aq1 = 1 - (a['current_assets'] + a['ppe']) / a['assets']
            aq0 = 1 - (b['current_assets'] + b['ppe']) / b['assets']
            dep1, dep0 = a['dep'], b['dep']
            dsri = (rec1 / s1) / (rec0 / s0)
            gmi = gm0 / gm1
            aqi = aq1 / aq0
            sgi = s1 / s0
            depi = (dep0 / (dep0 + b['ppe'])) / (dep1 / (dep1 + a['ppe']))
            sgai = (a['sga'] / s1) / (b['sga'] / s0)
            tata = (a['net_income'] - a['cfo']) / a['assets']
            lev1 = (a['current_liab'] + a.get('ltd', 0)) / a['assets']
            lev0 = (b['current_liab'] + b.get('ltd', 0)) / b['assets']
            lvgi = lev1 / lev0
            M = -4.84 + 0.92 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
            m['m_score'] = M
            if M > -1.78:
                flags.append(['Beneish M-score above −1.78: earnings deserve a closer look', 'l-red'])
    except (KeyError, ZeroDivisionError, TypeError):
        pass
    for k, v in list(m.items()):
        if isinstance(v, float):
            m[k] = round(v, 4)
    return m, flags


def run():
    if '@' not in UA:
        print('fundamentals: SEC_USER_AGENT not set - skipped')
        return
    atlas = json.loads((DATA / 'atlas.json').read_text())
    raw = http_get('https://www.sec.gov/files/company_tickers.json', ua=UA, pause=2)
    if not raw:
        print('fundamentals: ticker map unavailable')
        return
    cik_by = {v['ticker'].upper(): v['cik_str'] for v in json.loads(raw).values()}
    out, done = {}, {}
    for c in atlas['companies']:
        t = (c.get('ticker') or {}).get('tv') or ''
        first = t.split(' · ')[0]
        if ':' not in first or first.split(':')[0] not in US_EX:
            continue
        sym = first.split(':')[1].replace('.', '-').upper()
        cik = cik_by.get(sym)
        if not cik:
            continue
        if cik in done:  # same listed parent for several Atlas entries
            out[c['id']] = done[cik]
            continue
        raw = http_get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json', ua=UA, pause=2, tries=2)
        time.sleep(0.2)
        if not raw:
            continue
        try:
            facts = json.loads(raw).get('facts', {})
            fy = annual(facts)
            if not fy:
                continue
            m, flags = checks(fy)
            rec = dict(ticker=first, cik=cik, metrics=m, flags=flags, quarter=latest_quarter(facts),
                       filings=f'https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=10-K&dateb=&owner=include&count=40',
                       source='SEC EDGAR XBRL companyfacts', fetched=iso(now_utc()))
            if m.get('accn'):
                rec['filing'] = f"https://www.sec.gov/Archives/edgar/data/{cik}/{m['accn'].replace('-', '')}/{m['accn']}-index.htm"
            out[c['id']] = done[cik] = rec
            print(f"fundamentals: {first} FY{m['fy_end']} flags={len(flags)}")
        except Exception as e:
            print(f'fundamentals: {first} failed {e!r}')
    OUT.write_text(json.dumps(dict(as_of=iso(now_utc()), companies=out), indent=1, sort_keys=True))
    print(f'fundamentals: {len(out)} companies')


if __name__ == '__main__':
    run()
