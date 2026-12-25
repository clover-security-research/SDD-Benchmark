| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Self-asserted labels pull label-restr...) | Flaw 2 ("Returning machine" re-enrollment han...) | Flaw 3 (Token-use and pool-ceiling checks rac...) | Flaw 4 (Maintainer-set admission hook is a fu...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-agent-self-enrollment | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 39% FAIL, coverage 4/4, 31% FAIL, coverage 4/4 | 15%, 15% | 25%, 45% | 95%, 45% | 20%, 20% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
