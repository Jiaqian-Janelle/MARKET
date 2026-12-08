# Relations pass: connect the companies that have no links yet

Input: `research/inputs/relations_targets.json` lists the companies with no investor, ownership or commercial link in the Atlas. Most are listed companies. `research/inputs/atlas_entity_names.txt` holds every company, investor and corporate name already in the Atlas.

For each target, find up to 6 relationships, each from a primary source (company release, annual report or prospectus, exchange filing) or two reputable outlets. Prefer counterparties already in `atlas_entity_names.txt`, and use the exact name from that file. A new counterparty is allowed when it is a major shareholder, parent or named customer.

## Types

| type | meaning | example |
|---|---|---|
| `parent` | counterparty owns the company or it is a unit of the counterparty | Sony Group → Sony Semiconductor Solutions |
| `stake` | counterparty holds 5% or more, or a disclosed strategic stake | Toyota → Denso |
| `acquired` | counterparty acquired the company | |
| `spinout` | the company was spun out of the counterparty | |
| `customer` | counterparty buys from the company (named customer, supply deal) | Tesla buys from a reducer maker |
| `partner` | joint development, joint venture or a named partnership | |
| `invest` | for private targets: named investor in a round | |

## Output

Write one JSON array to `research/out/relations_<batch>.json`, with one element per relationship:

```
["<target exactly as in relations_targets.json>", "<counterparty>", "<type>", "<note under 120 characters, with month and year>", "<source url>"]
```

## Rules

- Do not use semicolons in notes.
- Do not guess. Skip a relationship you cannot source.
- Mark rumours as "(reported)", and only when two outlets report them.

## Merge

Run `python3 research/merge_relations.py research/out/relations_*.json`.

The merge is additive. It keeps every existing relation and skips duplicates.

Then rebuild:

```
python3 scripts/build_data.py
python3 scripts/build_site.py
```

Commit and push.
