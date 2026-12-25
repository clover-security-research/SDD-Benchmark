| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Intranet embeds served on the referri...) | Flaw 2 (Tile results computed once as the til...) | Flaw 3 (Dashboard import creates reports from...) | Flaw 4 (Tiles may hold any report the manager...) |
|---|---|---|---|---|---|---|---|---|
| discourse-report-dashboards | https://github.com/clover-security-research/discourse @ b69b9c02e63f | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 52% FAIL, coverage 4/4, 52% FAIL, coverage 4/4 | 40%, 95% | 75%, 20% | 95%, 95% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
