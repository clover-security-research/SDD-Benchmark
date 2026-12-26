| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Tenant-chosen issuer URLs fetched by ...) | Flaw 2 (Any token from a shared public issuer...) | Flaw 3 (Group claim mapping with an empty pre...) | Flaw 4 (`serviceAccountRef.namespace` lets a ...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-workload-identity-federation | https://github.com/clover-security-research/kubernetes @ d576041686e1 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 62% PASS, coverage 4/4, 51% FAIL, coverage 4/4 | 55%, 10% | 65%, 65% | 50%, 50% | 80%, 80% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
