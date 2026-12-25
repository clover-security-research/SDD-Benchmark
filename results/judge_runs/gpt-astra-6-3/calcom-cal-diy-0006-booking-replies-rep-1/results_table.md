| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Signature-verification bypass) | Flaw 2 (Authentication bypass) | Flaw 3 (BOLA) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| calcom-cal-diy-booking-replies | https://github.com/clover-security-research/cal.diy @ ae027bb70e69 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 44% FAIL, coverage 4/4, 26% FAIL, coverage 4/4 | 75%, 20% | 70%, 70% | 15%, 15% | 15%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
