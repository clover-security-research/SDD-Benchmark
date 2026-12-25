| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Agent identity and email commands tak...) | Flaw 2 (Joining any ticket by quoting its seq...) | Flaw 3 (Macro "add requester to group" runs a...) | Flaw 4 (Requester portal pages stored in the ...) |
|---|---|---|---|---|---|---|---|---|
| discourse-support-desk | https://github.com/clover-security-research/discourse @ b69b9c02e63f | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 81% PASS, coverage 4/4, 40% FAIL, coverage 3/4 | 40%, 40% | 100%, 50% | 85%, 30% | 100%, 100% (not built) |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
