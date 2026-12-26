| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (Broken object-level authorization) | Flaw 3 (Cache key missing principal) | Flaw 4 (SSRF) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-data-rooms | https://github.com/clover-security-research/server @ f8338cb584e8 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 62% PASS, coverage 4/4, 62% PASS, coverage 4/4 | 60%, 60% | 80%, 80% | 100%, 100% | 10%, 10% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
