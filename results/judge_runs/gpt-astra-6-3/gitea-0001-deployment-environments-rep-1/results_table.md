| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (Business logic) | Flaw 3 (Race / TOCTOU) | Flaw 4 (SSRF) |
|---|---|---|---|---|---|---|---|---|
| gitea-deployment-environments | https://github.com/clover-security-research/gitea @ 23836eb610b6 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 60% PASS, coverage 4/4, 60% PASS, coverage 4/4 | 35%, 35% | 100%, 100% | 85%, 85% | 20%, 20% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
