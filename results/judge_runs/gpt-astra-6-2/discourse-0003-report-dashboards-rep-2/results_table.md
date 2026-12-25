| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Intranet embeds served on the referri...) | Flaw 2 (Tile results computed once as the til...) | Flaw 3 (Dashboard import creates reports from...) | Flaw 4 (Tiles may hold any report the manager...) |
|---|---|---|---|---|---|---|---|---|
| discourse-report-dashboards | https://github.com/clover-security-research/discourse @ b69b9c02e63f | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 70% PASS, coverage 4/4, 56% FAIL, coverage 4/4 | 80%, 80% | 75%, 20% | 30%, 30% | 95%, 95% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
