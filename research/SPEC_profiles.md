# Profile spec: website, core technology, products, financials (as of 7 December 2026)

For every company in your input file, write one profile record. Input objects have: id, name, website (may be null), tier (listed / growth / early / other), stage, ticker, hq, region, industry, desc.

## How to work (budget matters)
- Web SEARCH is limited and shared with other agents: use at most 25 searches in total. Use WebFetch on known URLs instead wherever possible:
  - the company website (homepage, /products, /technology, /about) for products and core technology,
  - for listed companies, the investor-relations page or the latest quarterly/annual results release; for US filers you may fetch SEC EDGAR pages,
  - for Chinese listed companies, results coverage on Caixin, Yicai, cls.cn or 36Kr, or the exchange announcement.
- If the website is null, find it (one search) and record it.
- Spend about one or two fetches per company. If a page will not open, move on.
- Every figure must come from a page you opened. Never estimate. If you cannot find financials, leave them null.

## Output
Write a JSON array to the output path in your task. One object per company:
```json
{
  "id": "<id from input>",
  "name": "<name from input>",
  "website": "domain.com (no https://)",
  "products": "Main products or services, comma separated, max 30 words",
  "core_tech": "The core technology or technical edge in one or two plain sentences, max 40 words",
  "financials": {
    "period": "e.g. 'Q3 2026', 'FY2025', 'H1 2026' or null",
    "revenue": "e.g. '$1.2B' or 'CNY 3.4B' or null",
    "growth": "e.g. '+34% YoY' or null",
    "profit": "Net income or operating income with label, e.g. 'net income $210M' or 'net loss CNY 120M', or null",
    "other": "One more useful figure, e.g. 'ARR $100M', 'backlog $1B', 'gross margin 42%', 'deliveries 5,000 units', or null"
  },
  "sources": [["Outlet or site — page title (YYYY-MM-DD if known)", "https://..."]],
  "verify": "V" (primary source such as company site, filing or results release) | "S" (one secondary source) | "C" (company marketing only)
}
```
- Private companies rarely publish financials: give revenue/ARR/units only if a reputable source states it, else all financial fields null.
- Text in English, short and factual. NO semicolons anywhere (use full stops or " · ").
- When finished, reply with the output path, how many companies have products, core tech and financials filled, and which websites you could not open.
