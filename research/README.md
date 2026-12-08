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

## Example prompt for Claude Code (other regions)
> Read research/SPEC_companies.md. The database already holds the companies in research/inputs/existing_companies.txt, skip them. Run 5 agents in parallel, each writing research/out/out_<region>.json:
> 1. eu: about 45 companies in Europe and the UK across all six layers (materials, energy, semis, compute, models and agents, autonomous machines), plus key research labs (for example Mistral, Helsing, Wayve, ASML, Infineon, NEURA peers, Agile Robots, ANYbotics, Exotec, Quantum Systems, Isar Aerospace is out of scope).
> 2. jkt: about 40 companies in Japan, Korea and Taiwan (for example Sony, Preferred Networks, Sakana AI, Kawasaki Robotics, Samsung, SK hynix, Hyundai robotics units, Rainbow Robotics, Doosan Robotics, TSMC, MediaTek, Quanta, Wistron, Delta).
> 3. il: about 15 companies in Israel (for example Mobileye, AI21, Nvidia Israel programmes, defence autonomy and chip startups).
> 4. me: about 12 companies and capital sources in the Middle East (for example G42, MGX, Technology Innovation Institute, humanoid and drone programmes in the UAE and Saudi Arabia).
> 5. other: about 20 companies in Canada, Singapore, India, Australia and elsewhere (for example Sanctuary AI, Cohere, Waabi, Kinova, Clearpath, and leading Indian robotics and AI startups).
> Then run python3 research/merge_companies.py, rebuild with scripts/build_data.py and scripts/build_site.py, and commit and push.
