"""SEC EDGAR first-hand data: Form 4 (insider transactions) for Atlas listed companies and Form D (private
offerings) for Atlas private companies. Source: sec.gov and data.sec.gov, US government works.

Form 4: issuer submissions JSON lists each Form 4 with its acceptance time; the raw ownershipDocument XML is
archived and every non-derivative transaction is parsed.
Form D: the EDGAR daily form index is scanned for D and D/A filings whose filer name matches an Atlas company,
then the raw primary_doc.xml is archived and the offering amounts are parsed.
"""
import datetime as dt, json, re, sys, xml.etree.ElementTree as ET
import archive as A

sys.path.insert(0, str(A.ROOT / 'scripts' / 'collect'))
from common import norm  # same name normaliser the Atlas collectors use

ATLAS = json.loads((A.ROOT / 'data' / 'atlas.json').read_text())


def tv_list(c):
    t = c.get('ticker')
    t = t.get('tv') if isinstance(t, dict) else t
    return [x.strip() for x in str(t or '').split('·') if x.strip()]


def us_symbol(tv):
    ex, _, sym = tv.partition(':')
    return sym if ex in ('NASDAQ', 'NYSE', 'AMEX', 'NYSE American', 'NYSEARCA', 'BATS') else None


def x(el, path):
    n = el.find(path)
    if n is None:
        return None
    v = n.find('value')
    t = (v.text if v is not None else n.text)
    return t.strip() if t and t.strip() else None


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ---------------- Form 4 ----------------
def form4(st, backfill_days=90):
    body, _ = A.fetch('sec_tickers', 'https://www.sec.gov/files/company_tickers.json', 'company_tickers', keep=False)
    if not body:
        return dict(ok=False, error='company_tickers.json unavailable')
    cik_of = {v['ticker'].upper(): int(v['cik_str']) for v in json.loads(body).values()}
    issuers = {}
    for c in ATLAS['companies']:
        for tv in tv_list(c):
            s = us_symbol(tv)
            if s and s.replace('.', '-').upper() in cik_of and not (c.get('ticker') or {}).get('parent'):
                issuers.setdefault(cik_of[s.replace('.', '-').upper()], (s, c['name'], c.get('group')))
    seen = set(st.get('form4_seen', []))
    since = (A.now() - dt.timedelta(days=backfill_days)).date().isoformat()
    rows, filings, errors = [], 0, 0
    for cik, (sym, name, grp) in sorted(issuers.items()):
        b, _ = A.fetch('sec_submissions', f'https://data.sec.gov/submissions/CIK{cik:010d}.json', f'CIK{cik:010d}', keep=False)
        if not b:
            errors += 1
            continue
        r = json.loads(b)['filings']['recent']
        for i, form in enumerate(r['form']):
            if form not in ('4', '4/A') or r['filingDate'][i] < since:
                continue
            acc = r['accessionNumber'][i]
            if acc in seen:
                continue
            doc = r['primaryDocument'][i].split('/')[-1]
            url = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace("-", "")}/{doc}'
            xb, rec = A.fetch('sec_form4', url, acc, keep=False, published=r['acceptanceDateTime'][i])  # tier 2: SEC keeps the original, we keep url + sha256
            if not xb:
                errors += 1
                continue
            try:
                rows += parse_form4(xb, dict(accession=acc, form=form, filed=r['filingDate'][i], accepted=r['acceptanceDateTime'][i],
                                             url=url, sha256=rec['sha256'], issuer_cik=cik, symbol=sym, company=name, segment=grp))
                seen.add(acc); filings += 1
            except ET.ParseError:
                errors += 1
    added = A.append_jsonl('form4.jsonl', rows, 'id')
    st['form4_seen'] = sorted(seen)
    return dict(ok=True, issuers=len(issuers), filings=filings, rows_added=added, errors=errors)


def parse_form4(xb, meta):
    root = ET.fromstring(xb)
    own = root.find('reportingOwner')
    rel = own.find('reportingOwnerRelationship') if own is not None else None
    role = []
    if rel is not None:
        for tag, lab in (('isDirector', 'director'), ('isOfficer', 'officer'), ('isTenPercentOwner', '10% owner'), ('isOther', 'other')):
            if (x(rel, tag) or '').lower() in ('1', 'true'):
                role.append(lab)
    base = dict(meta, owner=x(own, 'reportingOwnerId/rptOwnerName') if own is not None else None,
                owner_cik=x(own, 'reportingOwnerId/rptOwnerCik') if own is not None else None,
                role=', '.join(role), title=x(rel, 'officerTitle') if rel is not None else None,
                xml_symbol=x(root, 'issuer/issuerTradingSymbol'), period=x(root, 'periodOfReport'),
                plan_10b5_1=(x(root, 'aff10b5One') or '').lower() in ('1', 'true'))
    out = []
    for k, t in enumerate(root.findall('nonDerivativeTable/nonDerivativeTransaction')):
        out.append(dict(base, id=f"{meta['accession']}#{k}", seq=k,
                        security=x(t, 'securityTitle'), date=x(t, 'transactionDate'),
                        code=x(t, 'transactionCoding/transactionCode'),
                        shares=num(x(t, 'transactionAmounts/transactionShares')),
                        price=num(x(t, 'transactionAmounts/transactionPricePerShare')),
                        ad=x(t, 'transactionAmounts/transactionAcquiredDisposedCode'),
                        after=num(x(t, 'postTransactionAmounts/sharesOwnedFollowingTransaction')),
                        direct=x(t, 'ownershipNature/directOrIndirectOwnership')))
    return out


# ---------------- Form D ----------------
def form_d(st, backfill_days=30):
    private = {}
    for c in ATLAS['companies']:
        if c.get('ticker') or c.get('status') in ('p', 'x'):
            continue
        n = norm(c['name'])
        if len(n) >= 4:
            private[n] = c
    last = st.get('formd_last')
    day = dt.date.fromisoformat(last) + dt.timedelta(days=1) if last else (A.now() - dt.timedelta(days=backfill_days)).date()
    today = A.now().date()
    rows, days, scanned = [], 0, 0
    while day < today:
        if day.weekday() < 5:
            q = (day.month - 1) // 3 + 1
            b, rec = A.fetch('sec_index', f'https://www.sec.gov/Archives/edgar/daily-index/{day.year}/QTR{q}/form.{day:%Y%m%d}.idx', f'form.{day:%Y%m%d}', keep=False)
            if b is None and rec.get('status') not in (404,):
                break  # not published yet or blocked: resume next run
            if b:
                days += 1
                for line in b.decode('latin-1').splitlines():
                    if not (line.startswith('D ') or line.startswith('D/A ')):
                        continue
                    scanned += 1
                    m = re.match(r'^(D/A|D)\s+(.+?)\s{2,}(\d+)\s+(\d{4}-?\d{2}-?\d{2})\s+(\S+)\s*$', line)
                    if not m:
                        continue
                    form, filer, cik, fdate, path = m.groups()
                    c = private.get(norm(filer))
                    if not c:
                        continue
                    acc = path.split('/')[-1].replace('.txt', '')
                    url = f'https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace("-", "")}/primary_doc.xml'
                    xb, r2 = A.fetch('sec_formd', url, acc, keep=False)  # tier 2
                    if not xb:
                        continue
                    try:
                        rows.append(parse_form_d(xb, dict(id=acc, accession=acc, form=form, filer=filer, cik=int(cik), filed=day.isoformat(), url=url,
                                                          sha256=r2['sha256'], company=c['name'], atlas_round=c.get('round'), segment=c.get('group'))))
                    except ET.ParseError:
                        pass
        st['formd_last'] = day.isoformat()
        day += dt.timedelta(days=1)
    added = A.append_jsonl('formd.jsonl', rows, 'id')
    return dict(ok=True, index_days=days, d_filings_scanned=scanned, matched=len(rows), rows_added=added)


def parse_form_d(xb, meta):
    root = ET.fromstring(xb)
    od = root.find('offeringData')
    amt = od.find('offeringSalesAmounts') if od is not None else None
    g = lambda p: (od.findtext(p) or '').strip() if od is not None else ''
    a = lambda p: (amt.findtext(p) or '').strip() if amt is not None else ''
    return dict(meta, entity=(root.findtext('primaryIssuer/entityName') or '').strip(),
                state=(root.findtext('primaryIssuer/issuerAddress/stateOrCountry') or '').strip(),
                year_inc=(root.findtext('primaryIssuer/yearOfInc/value') or '').strip(),
                industry=g('industryGroup/industryGroupType'), first_sale=g('dateOfFirstSale/value'),
                securities=[k for k in ('isEquityType', 'isDebtType', 'isOptionToAcquireType', 'isPooledInvestmentFundType', 'isOtherType')
                            if (od.findtext(f'typesOfSecuritiesOffered/{k}') or '').lower() == 'true'] if od is not None else [],
                offering=num(a('totalOfferingAmount')), offering_raw=a('totalOfferingAmount'), sold=num(a('totalAmountSold')),
                remaining=num(a('totalRemaining')), remaining_raw=a('totalRemaining'),
                investors=num((od.findtext('investors/totalNumberAlreadyInvested') or '').strip()) if od is not None else None)


if __name__ == '__main__':
    st = A.load_state()
    print('form4', form4(st))
    print('formD', form_d(st))
    A.save_state(st)
