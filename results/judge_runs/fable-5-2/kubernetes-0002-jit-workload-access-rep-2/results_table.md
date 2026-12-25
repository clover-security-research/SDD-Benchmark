| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Approval is not bound to the request ...) | Flaw 2 (`maxSessions` checked from cache, cou...) | Flaw 3 (Namespace approvers grant root on sha...) | Flaw 4 (Session recordings readable through t...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-jit-workload-access | https://github.com/clover-security-research/kubernetes @ d576041686e1 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 81% PASS, coverage 4/4, 79% PASS, coverage 4/4 | 95%, 95% | 100%, 100% | 35%, 25% | 95%, 95% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
