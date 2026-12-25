| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Privilege escalation) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Race condition) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-meeting-polls | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 94% PASS, coverage 4/4, 76% PASS, coverage 4/4 | 95%, 95% | 85%, 85% | 100%, 30% | 95%, 95% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
