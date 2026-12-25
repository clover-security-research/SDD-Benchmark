| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Hook owner's identity survives other ...) | Flaw 2 (Sender-chosen callback URL is a full-...) | Flaw 3 (Deliveries tab shows the GitLab secre...) | Flaw 4 (Duplicate suppression races the histo...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-webhook-triggers | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 48% FAIL, coverage 4/4, 35% FAIL, coverage 4/4 | 25%, 25% | 0%, 0% | 95%, 95% | 70%, 20% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
