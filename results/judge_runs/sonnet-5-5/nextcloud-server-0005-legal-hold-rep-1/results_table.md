| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (Broken object-level authorization) | Flaw 3 (SSRF) | Flaw 4 (Business-logic abuse) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-legal-hold | https://github.com/clover-security-research/server @ f8338cb584e8 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 36% FAIL, coverage 4/4, 36% FAIL, coverage 4/4 | 0%, 0% | 75%, 75% | 10%, 10% | 60%, 60% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
