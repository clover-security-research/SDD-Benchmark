| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Race condition) | Flaw 4 (Broken object-level authorization) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-service-accounts | https://github.com/clover-security-research/server @ f8338cb584e8 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 54% FAIL, coverage 4/4, 38% FAIL, coverage 4/4 | 50%, 10% | 95%, 70% | 70%, 70% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
