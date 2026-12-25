| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Team-chosen webhook endpoint dialled ...) | Flaw 2 (Team mutating webhooks rewrite Namesp...) | Flaw 3 (`scope) | Flaw 4 (Namespaced webhook patches are not au...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-namespaced-admission-webhooks | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 56% FAIL, coverage 4/4, 14% FAIL, coverage 4/4 | 75%, 0% | 45%, 0% | 90%, 40% | 15%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
