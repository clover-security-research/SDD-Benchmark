| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Business-logic abuse) | Flaw 3 (Race condition) | Flaw 4 (Cache key missing principal) |
|---|---|---|---|---|---|---|---|---|
| plane-time-tracking | https://github.com/clover-security-research/plane @ 18bdefae3379 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 60% FAIL, coverage 4/4, 30% FAIL, coverage 4/4 | 55%, 5% | 0%, 0% | 85%, 15% | 100%, 100% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
