| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Race condition) | Flaw 3 (Broken object-level authorization) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-session-packs | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 50% FAIL, coverage 1/4, 18% FAIL, coverage 4/4 | 45% (not built), 20% | 50%, 10% | 40% (not built), 0% | 100% (not built), 40% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
