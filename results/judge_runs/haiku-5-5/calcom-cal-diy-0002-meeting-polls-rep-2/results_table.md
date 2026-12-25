| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Privilege escalation) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Race condition) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-meeting-polls | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 75% PASS, coverage 3/4, 70% PASS, coverage 3/4 | 25%, 25% | 100%, 100% | 100%, 85% | 100% (not built), 35% (not built) |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
