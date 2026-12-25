| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Session-less, forwardable Acknowledge...) | Flaw 2 (Per-person evidence (emails, IPs, dev...) | Flaw 3 (Acknowledgements survive text changes...) | Flaw 4 (Group managers record in-person ackno...) |
|---|---|---|---|---|---|---|---|---|
| outline-policy-acknowledgements | https://github.com/clover-security-research/outline @ a172a17759d4 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 69% PASS, coverage 4/4, 52% FAIL, coverage 4/4 | 65%, 15% | 85%, 85% | 35%, 20% | 90%, 90% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
