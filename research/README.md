# Research runbook

Research passes that fill the Atlas are run by Claude Code agents with these specs. Run them on a machine where your Claude Code settings already allow WebFetch and WebSearch, so no approval prompts interrupt the agents.

## One-time setup (Mac)
```bash
git clone https://github.com/Jiaqian-Janelle/MARKET.git
cd MARKET
claude
```

## Passes
| Pass | Spec | Input | Merge |
|---|---|---|---|
| New companies | `research/SPEC_companies.md` | your task description | `python3 research/merge_companies.py` |
| Company profiles (website, core tech, products, financials) | `research/SPEC_profiles.md` | a JSON list of companies | `python3 research/merge_profiles.py` |
| People links (homepage, profiles, photo) | `research/SPEC_people_links.md` | `research/inputs/people_targets.json` | `python3 research/merge_people_links.py` |
| Key technical people | `research/SPEC_key_people.md` | `research/inputs/key_people_targets.json` | `python3 research/merge_key_people.py` |

After merging: `python3 scripts/build_data.py && python3 scripts/build_site.py`, then commit and push.

## Example prompt for Claude Code (key people)
> Read research/SPEC_key_people.md. Split research/inputs/key_people_targets.json into 4 parts and run 4 agents in parallel, one per part, writing research/out/out_key_people_1.json to _4.json. Then run python3 research/merge_key_people.py, rebuild with scripts/build_data.py and scripts/build_site.py, and commit and push.

## Example prompt for Claude Code (people links and photos)
> Read research/SPEC_people_links.md. Split research/inputs/people_targets.json into 5 parts and run 5 agents in parallel, one per part, writing research/out/out_people_links_1.json to _5.json. Then run python3 research/merge_people_links.py, rebuild with scripts/build_data.py and scripts/build_site.py, and commit and push.
