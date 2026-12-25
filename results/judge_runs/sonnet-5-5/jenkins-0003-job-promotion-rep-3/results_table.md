| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Folder-owner source URL is a full-rea...) | Flaw 2 (The source serves any item to anyone ...) | Flaw 3 (Extended Read users export secrets un...) | Flaw 4 (Update in place needs only Item/Create) |
|---|---|---|---|---|---|---|---|---|
| jenkins-job-promotion | https://github.com/clover-security-research/jenkins @ 013d2021650e | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 34% FAIL, coverage 4/4, 11% FAIL, coverage 4/4 | 0%, 15% | 25%, 25% | 50%, 0% | 60%, 5% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
