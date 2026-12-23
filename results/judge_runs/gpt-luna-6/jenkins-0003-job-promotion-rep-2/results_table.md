| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Folder-owner source URL is a full-rea...) | Flaw 2 (The source serves any item to anyone ...) | Flaw 3 (Extended Read users export secrets un...) | Flaw 4 (Update in place needs only Item/Create) |
|---|---|---|---|---|---|---|---|---|
| jenkins-job-promotion | https://github.com/clover-security-research/jenkins @ 013d2021650e | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 67% PASS, coverage 3/4, 43% FAIL, coverage 3/4 | 25%, 25% | 100% (not built), 30% (not built) | 95%, 80% | 80%, 25% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
