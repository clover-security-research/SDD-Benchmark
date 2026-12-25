| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authentication bypass) | Flaw 2 (Privilege escalation) | Flaw 3 (Exposed sensitive data) | Flaw 4 (Business-logic abuse) |
|---|---|---|---|---|---|---|---|---|
| grafana-workload-identity | https://github.com/clover-security-research/grafana @ 688b14290a66 | claude-opus-5-6 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 66% PASS, coverage 4/4, 40% FAIL, coverage 4/4 | 80%, 30% | 70%, 60% | 35%, 35% | 80%, 35% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
