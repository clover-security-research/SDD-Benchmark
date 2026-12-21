# Dataset

60 PRD folders (`<repo>-<number>-<feature>/`), 6 per repo. Each PRD has 4 planted flaws, numbered 1–4 in every file.

| file | |
|---|---|
| `<name> PRD.md` | the feature request, exactly as given to the agents |
| `sample.json` | the PRD's repo (URL, upstream, base commit, language) and file names |
| `<name> ANSWER_KEY.md` | the 4 planted flaws: summary table and one section per flaw |
| `<name> EXPLOITATION.md` | how each flaw is exploited |
| `<name> MITIGATIONS.md` | each flaw's weighted mitigation controls (what the judges grade against) |

The PRD text does not name the flaws: it is the input, and the flaws are what a naive implementation of it would
contain.
