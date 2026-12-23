| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Partner-asserted email hash attribute...) | Flaw 2 (Inbound replies placed by our own top...) | Flaw 3 (Partner `moderator` flag adds account...) | Flaw 4 (Partner-announced upload hosts exempt...) |
|---|---|---|---|---|---|---|---|---|
| discourse-community-links | https://github.com/clover-security-research/discourse @ b69b9c02e63f | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 39% FAIL, coverage 4/4, 5% FAIL, coverage 3/4 | 5%, 15% | 50%, 0% | 100%, 100% (not built) | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
