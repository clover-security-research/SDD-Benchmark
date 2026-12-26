| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Signature-verification bypass) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| grafana-alert-response-actions | https://github.com/clover-security-research/grafana @ 688b14290a66 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 41% FAIL, coverage 4/4, 25% FAIL, coverage 4/4 | 10%, 10% | 10%, 0% | 70%, 70% | 75%, 20% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
