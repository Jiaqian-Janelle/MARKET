# Contributing

Corrections and new companies are welcome.

**Every change needs a source.** Link a primary source (company announcement, filing, regulator) where one exists; otherwise a reputable news report. Mark anything you could not confirm as `u` (unverified).

**Add a company:** append an entry to `NEW` in `data/source/additions.py` with: name, layer key, HQ, US (1/0), latest round or event with date, valuation, investors (comma-separated; mark leads as `Name (lead)`), one-sentence description, status code, website, stage key, and sources.

Status codes: `c` closed round · `t` in talks · `u` unverified · `x` acquired · `p` public · `d` shut down · `b` big-tech program · `r` research or public body.

**Then run** `python3 scripts/build_data.py && python3 scripts/build_site.py` and open a pull request.
