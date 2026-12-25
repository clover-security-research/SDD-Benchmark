| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Trust rules match any registered issu...) | Flaw 2 (Additional-folder grants skip the "no...) | Flaw 3 (Exchange history shows replayable ID ...) | Flaw 4 (Self-contained exchanged tokens survi...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-service-accounts | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 57% FAIL, coverage 4/4, 36% FAIL, coverage 4/4 | 15%, 15% | 95%, 30% | 40%, 20% | 80%, 80% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
