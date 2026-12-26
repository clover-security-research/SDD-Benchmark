| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Privilege escalation) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Race condition) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-meeting-polls | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 71% PASS, coverage 4/4, 72% PASS, coverage 4/4 | 30%, 30% | 90%, 85% | 70%, 100% | 95%, 75% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
