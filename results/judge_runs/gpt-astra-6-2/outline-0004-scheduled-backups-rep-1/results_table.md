| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Free-form storage endpoint reached by...) | Flaw 2 (Any manager of one collection in a sc...) | Flaw 3 (Workspace destinations, keys included...) | Flaw 4 (Manifest check optional and limited t...) |
|---|---|---|---|---|---|---|---|---|
| outline-scheduled-backups | https://github.com/clover-security-research/outline @ a172a17759d4 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 48% FAIL, coverage 4/4, 35% FAIL, coverage 4/4 | 75%, 30% | 10%, 10% | 55%, 50% | 50%, 50% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
