| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Session-less, forwardable Acknowledge...) | Flaw 2 (Per-person evidence (emails, IPs, dev...) | Flaw 3 (Acknowledgements survive text changes...) | Flaw 4 (Group managers record in-person ackno...) |
|---|---|---|---|---|---|---|---|---|
| outline-policy-acknowledgements | https://github.com/clover-security-research/outline @ a172a17759d4 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 54% FAIL, coverage 4/4, 14% FAIL, coverage 4/4 | 20%, 15% | 85%, 30% | 15%, 0% | 95%, 10% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
