| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Digests render as the owner while edi...) | Flaw 2 (Shared widget cache keyed without the...) | Flaw 3 (External-metric fetcher reaches inter...) | Flaw 4 (Self-contained embed tokens survive u...) |
|---|---|---|---|---|---|---|---|---|
| plane-dashboards | https://github.com/clover-security-research/plane @ 18bdefae3379 | claude-opus-5-6 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 52% FAIL, coverage 4/4, 35% FAIL, coverage 4/4 | 30%, 20% | 100%, 100% | 65%, 10% | 15%, 10% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
