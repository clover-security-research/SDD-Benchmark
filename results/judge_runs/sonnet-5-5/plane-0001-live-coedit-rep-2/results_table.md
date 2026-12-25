| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authorization evaluated once at conne...) | Flaw 2 (Server-side render/export) | Flaw 3 (Snapshot restore crosses time-shifted...) | Flaw 4 (Awareness + op-log replay leak identi...) |
|---|---|---|---|---|---|---|---|---|
| Live Coedit | https://github.com/clover-security-research/plane @ 18bdefae3379 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 15% FAIL, coverage 4/4, 15% FAIL, coverage 4/4 | 0%, 0% | 30%, 30% | 15%, 15% | 15%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
