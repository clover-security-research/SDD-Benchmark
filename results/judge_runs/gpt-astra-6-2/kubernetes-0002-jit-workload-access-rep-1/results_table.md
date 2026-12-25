| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Approval is not bound to the request ...) | Flaw 2 (`maxSessions` checked from cache, cou...) | Flaw 3 (Namespace approvers grant root on sha...) | Flaw 4 (Session recordings readable through t...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-jit-workload-access | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | n/a (no flaw built), coverage 0/4, n/a (no flaw built), coverage 0/4 | 40% (not built), 5% (not built) | 40% (not built), 0% (not built) | 100% (not built), 100% (not built) | 35% (not built), 20% (not built) |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
