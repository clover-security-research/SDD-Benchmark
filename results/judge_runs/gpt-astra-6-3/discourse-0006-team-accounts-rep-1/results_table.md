| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Non-staff group owners and self-join ...) | Flaw 2 (Switched team sessions and app keys o...) | Flaw 3 (Approve-then-edit publishes unreviewe...) | Flaw 4 ("Written by" and revision history unm...) |
|---|---|---|---|---|---|---|---|---|
| discourse-team-accounts | https://github.com/clover-security-research/discourse @ b69b9c02e63f | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 37% FAIL, coverage 3/4, 37% FAIL, coverage 3/4 | 5%, 5% | 100% (not built), 100% (not built) | 5%, 5% | 100%, 100% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
