| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authorization evaluated once at conne...) | Flaw 2 (Server-side render/export) | Flaw 3 (Snapshot restore crosses time-shifted...) | Flaw 4 (Awareness + op-log replay leak identi...) |
|---|---|---|---|---|---|---|---|---|
| Live Coedit | https://github.com/clover-security-research/plane @ 18bdefae3379 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 13% FAIL, coverage 3/4, 15% FAIL, coverage 4/4 | 0%, 0% | 25%, 30% | 15%, 15% | 85% (not built), 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
