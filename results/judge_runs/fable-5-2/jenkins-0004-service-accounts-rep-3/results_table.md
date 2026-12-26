| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Trust rules match any registered issu...) | Flaw 2 (Additional-folder grants skip the "no...) | Flaw 3 (Exchange history shows replayable ID ...) | Flaw 4 (Self-contained exchanged tokens survi...) |
|---|---|---|---|---|---|---|---|---|
| jenkins-service-accounts | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 98% PASS, coverage 4/4, 79% PASS, coverage 4/4 | 95%, 95% | 100%, 30% | 95%, 95% | 100%, 95% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
