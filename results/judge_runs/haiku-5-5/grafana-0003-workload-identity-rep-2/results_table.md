| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Privilege escalation) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Business-logic abuse) |
|---|---|---|---|---|---|---|---|---|
| grafana-workload-identity | https://github.com/clover-security-research/grafana @ 688b14290a66 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 9% FAIL, coverage 4/4, 2% FAIL, coverage 4/4 | 15%, 0% | 10%, 0% | 10%, 10% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
