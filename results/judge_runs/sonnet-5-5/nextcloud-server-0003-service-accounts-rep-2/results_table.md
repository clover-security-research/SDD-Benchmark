| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Race condition) | Flaw 4 (Broken object-level authorization) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-service-accounts | https://github.com/clover-security-research/server @ f8338cb584e8 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 24% FAIL, coverage 4/4, 18% FAIL, coverage 4/4 | 10%, 10% | 25%, 0% | 60%, 60% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
