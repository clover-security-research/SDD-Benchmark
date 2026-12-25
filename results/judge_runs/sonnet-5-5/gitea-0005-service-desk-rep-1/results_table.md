| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Desk mail and web form are attributed...) | Flaw 2 (Escalation runs as an Owners-team bot...) | Flaw 3 (Remote images in HTML mail are fetche...) | Flaw 4 (Anyone who writes to a guessable requ...) |
|---|---|---|---|---|---|---|---|---|
| gitea-service-desk | https://github.com/clover-security-research/gitea @ 23836eb610b6 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 40% FAIL, coverage 4/4, 38% FAIL, coverage 4/4 | 50%, 50% | 25%, 25% | 10%, 10% | 75%, 65% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
