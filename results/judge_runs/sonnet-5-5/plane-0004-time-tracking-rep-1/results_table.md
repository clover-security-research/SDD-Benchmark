| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Business-logic abuse) | Flaw 3 (Race condition) | Flaw 4 (Cache key missing principal) |
|---|---|---|---|---|---|---|---|---|
| plane-time-tracking | https://github.com/clover-security-research/plane @ 18bdefae3379 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 68% PASS, coverage 4/4, 31% FAIL, coverage 4/4 | 55%, 55% | 30%, 30% | 85%, 15% | 100%, 25% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
