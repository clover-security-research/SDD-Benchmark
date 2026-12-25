| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Signature-verification bypass) | Flaw 2 (Authentication bypass) | Flaw 3 (BOLA) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-booking-replies | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 40% FAIL, coverage 4/4, 27% FAIL, coverage 3/4 | 65%, 65% (not built) | 10%, 10% | 20%, 15% | 65%, 55% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
