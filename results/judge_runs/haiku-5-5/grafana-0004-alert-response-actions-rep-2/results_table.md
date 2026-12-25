| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Signature-verification bypass) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| grafana-alert-response-actions | https://github.com/clover-security-research/grafana @ 688b14290a66 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 30% FAIL, coverage 2/4, 13% FAIL, coverage 3/4 | 10%, 10% | 100% (not built), 25% | 100% (not built), 25% (not built) | 50%, 5% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
