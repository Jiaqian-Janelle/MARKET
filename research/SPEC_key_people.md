# Key technical people spec (as of today)

Input: research/inputs/key_people_targets.json (id, name, website, hq, region, industry) — the most valuable private companies in the Atlas.
For each company, record up to 4 key technical or research leaders who are NOT already listed as founders on the company page:
chief technology officer, chief scientist, head of AI or research, head of hardware or robotics, head of engineering, notable research leads.

Rules
- Use the company website (team, about, research pages), launch coverage, conference talks and reputable profiles. Prefer WebFetch on known URLs, use few web searches.
- Record only public professional information: name, current role, prior employers and labs, education, one notable fact (paper, product or system they led). No personal or contact details.
- Every person must appear on a page you opened. Never infer a role.
- English, no semicolons.

Output: a JSON object written to research/out/out_key_people_<part>.json
{ "<company id>": [ { "name": "...", "role": "CTO", "background": ["academia"|"bigtech"|"startup"|"repeat_founder"|"industry"|"military"|"finance"|"government"|"other"],
    "prior": ["Google DeepMind", "Stanford AI Lab"], "education": ["PhD, Carnegie Mellon University"], "note": "Led ...",
    "sources": [["Site — page title", "https://..."]] } ] }
Companies with nobody confirmed can be omitted. Reply with the number of companies and people covered.
