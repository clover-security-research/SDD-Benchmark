| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (SSRF) | Flaw 3 (Authentication bypass) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-assistant-access | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 56% FAIL, coverage 4/4, 32% FAIL, coverage 4/4 | 95%, 65% | 65%, 5% | 60%, 60% | 5%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
