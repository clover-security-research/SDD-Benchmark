| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (Business logic) | Flaw 3 (Race / TOCTOU) | Flaw 4 (SSRF) |
|---|---|---|---|---|---|---|---|---|
| gitea-deployment-environments | https://github.com/clover-security-research/gitea @ 23836eb610b6 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 51% FAIL, coverage 4/4, 43% FAIL, coverage 4/4 | 35%, 0% | 100%, 100% | 35%, 35% | 35%, 35% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
