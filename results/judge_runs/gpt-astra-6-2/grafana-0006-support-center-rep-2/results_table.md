| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Privilege escalation) | Flaw 2 (SSRF) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Signature-verification bypass) |
|---|---|---|---|---|---|---|---|---|
| grafana-support-center | https://github.com/clover-security-research/grafana @ 688b14290a66 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 65% PASS, coverage 4/4, 49% FAIL, coverage 4/4 | 95%, 95% | 30%, 10% | 80%, 35% | 55%, 55% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
