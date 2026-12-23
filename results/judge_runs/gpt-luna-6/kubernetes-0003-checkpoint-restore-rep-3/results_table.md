| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Tenant store endpoints probed from th...) | Flaw 2 (Restore applies the archive's runtime...) | Flaw 3 (Archives (process memory) downloadabl...) | Flaw 4 (Forensic hold removable by the suspec...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-checkpoint-restore | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 52% FAIL, coverage 4/4, 29% FAIL, coverage 4/4 | 0%, 0% | 100%, 20% | 95%, 95% | 15%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
