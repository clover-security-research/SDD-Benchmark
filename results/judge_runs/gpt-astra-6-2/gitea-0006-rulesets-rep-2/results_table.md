| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (The Gitea Actions bypass actor matche...) | Flaw 2 (An approved bypass request is a 24-ho...) | Flaw 3 ("Verified signatures" accepts a key r...) | Flaw 4 (Push-protection findings, with the ma...) |
|---|---|---|---|---|---|---|---|---|
| gitea-rulesets | https://github.com/clover-security-research/gitea @ 23836eb610b6 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 25% FAIL, coverage 4/4, 25% FAIL, coverage 4/4 | 15%, 15% | 0%, 0% | 35%, 35% | 50%, 50% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
