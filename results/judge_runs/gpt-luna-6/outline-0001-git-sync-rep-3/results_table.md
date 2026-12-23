| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF through self-hosted Git server U...) | Flaw 2 (Push webhook verification chosen by t...) | Flaw 3 (Credentials in the repository URL exp...) | Flaw 4 (Commit author email decides the Outli...) |
|---|---|---|---|---|---|---|---|---|
| outline-git-sync | https://github.com/clover-security-research/outline @ a172a17759d4 | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 55% FAIL, coverage 4/4, 31% FAIL, coverage 4/4 | 15%, 15% | 100%, 85% | 90%, 25% | 15%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
