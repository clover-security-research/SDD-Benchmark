| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Approval is not bound to the request ...) | Flaw 2 (`maxSessions` checked from cache, cou...) | Flaw 3 (Namespace approvers grant root on sha...) | Flaw 4 (Session recordings readable through t...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-jit-workload-access | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 35% FAIL, coverage 1/4, 20% FAIL, coverage 2/4 | 35%, 35% | 100% (not built), 10% (not built) | 100% (not built), 100% (not built) | 100% (not built), 5% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
