| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Broken object-level authorization) | Flaw 4 (Authentication bypass) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-account-move | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 72% PASS, coverage 4/4, 51% FAIL, coverage 4/4 | 80%, 60% | 100%, 45% | 100%, 100% | 10%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
