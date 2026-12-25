| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (Signature-verification bypass) | Flaw 3 (SSRF) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| grafana-access-requests | https://github.com/clover-security-research/grafana @ 688b14290a66 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 56% FAIL, coverage 4/4, 29% FAIL, coverage 4/4 | 55%, 10% | 90%, 40% | 35%, 20% | 45%, 45% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
