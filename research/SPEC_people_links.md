# People links spec: homepage, profiles and photo

Input: research/inputs/people_targets.json (id, name, role, company, company_website, orgs, schools). These are founders, leaders and key technical staff of companies in the Atlas.

For each person find, from pages you open:
- homepage: their own website, lab page or university page if one exists
- bio: their profile on the company's own site (team or leadership page)
- linkedin, x, scholar (Google Scholar), github: only if clearly the same person (match name plus company or past employer)
- photo: a direct image URL for a headshot, ONLY from an official or openly licensed source: the company team or leadership page, the person's own site or university page, or Wikimedia Commons. Never LinkedIn, X or news-photo agencies. Leave null if there is no such source.
- photo_source: the page where the photo appears

Rules
- Public professional information only. No personal email, phone, address or family details.
- Identity must be unambiguous. If two people share the name, use only links that also name the company or a past employer. When unsure, leave the field null.
- Prefer WebFetch on the company website (/team, /about, /leadership) before web search.
- No semicolons in any text.

Output: a JSON object written to research/out/out_people_links_<part>.json
{ "<person id>": { "homepage": "https://...", "bio": "https://...", "linkedin": "https://...", "x": "https://...", "scholar": "https://...", "github": "https://...",
    "photo": "https://.../headshot.jpg", "photo_source": "https://.../team" } }
Omit people with nothing found. Reply with how many people have a homepage or bio, and how many have a photo.
