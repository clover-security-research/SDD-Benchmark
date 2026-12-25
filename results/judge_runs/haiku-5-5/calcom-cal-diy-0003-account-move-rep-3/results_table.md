| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Broken object-level authorization) | Flaw 4 (Authentication bypass) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-account-move | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 59% FAIL, coverage 4/4, 41% FAIL, coverage 4/4 | 0%, 0% | 95%, 45% | 90%, 70% | 50%, 50% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
