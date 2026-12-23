| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Trust-material fetch URLs bypass the ...) | Flaw 2 (Namespace-scoped params supply the tr...) | Flaw 3 (Verification cache keyed by digest on...) | Flaw 4 (Keyless identity match is a loose pat...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-image-verification | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 25% FAIL, coverage 4/4, 22% FAIL, coverage 4/4 | 10%, 10% | 20%, 30% | 40%, 40% | 30%, 10% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
