| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Hook owner's identity survives other ...) | Flaw 2 (Sender-chosen callback URL is a full-...) | Flaw 3 (Deliveries tab shows the GitLab secre...) | Flaw 4 (Duplicate suppression races the histo...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-webhook-triggers | https://github.com/clover-security-research/jenkins @ 013d2021650e | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 56% FAIL, coverage 4/4, 48% FAIL, coverage 4/4 | 35%, 35% | 5%, 0% | 100%, 100% | 85%, 55% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
