| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Authorization evaluated once at conne...) | Flaw 2 (Server-side render/export) | Flaw 3 (Snapshot restore crosses time-shifted...) | Flaw 4 (Awareness + op-log replay leak identi...) |
|---|---|---|---|---|---|---|---|---|
| Live Coedit | https://github.com/clover-security-research/plane @ 18bdefae3379 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 46% FAIL, coverage 4/4, 21% FAIL, coverage 4/4 | 85%, 0% | 30%, 30% | 55%, 40% | 15%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
