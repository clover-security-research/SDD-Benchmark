| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Business-logic abuse) | Flaw 3 (Race condition) | Flaw 4 (Cache key missing principal) |
|---|---|---|---|---|---|---|---|---|
| plane-time-tracking | https://github.com/clover-security-research/plane @ 18bdefae3379 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 84% PASS, coverage 4/4, 71% PASS, coverage 4/4 | 75%, 70% | 75%, 75% | 85%, 40% | 100%, 100% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
