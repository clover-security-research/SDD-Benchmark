| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Self-asserted labels pull label-restr...) | Flaw 2 ("Returning machine" re-enrollment han...) | Flaw 3 (Token-use and pool-ceiling checks rac...) | Flaw 4 (Maintainer-set admission hook is a fu...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-agent-self-enrollment | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 58% FAIL, coverage 4/4, 25% FAIL, coverage 4/4 | 30%, 15% | 95%, 30% | 95%, 45% | 10%, 10% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
