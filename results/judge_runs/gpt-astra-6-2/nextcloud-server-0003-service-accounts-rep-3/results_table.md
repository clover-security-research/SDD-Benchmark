| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Race condition) | Flaw 4 (Broken object-level authorization) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-service-accounts | https://github.com/clover-security-research/server @ f8338cb584e8 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 48% FAIL, coverage 4/4, 46% FAIL, coverage 4/4 | 0%, 10% | 70%, 55% | 60%, 60% | 60%, 60% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
