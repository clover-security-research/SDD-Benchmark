| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Permission increases apply to existin...) | Flaw 2 (App JWT key looked up by `kid` and ne...) | Flaw 3 (Manifest logo download reaches intern...) | Flaw 4 (User-to-server tokens carry the insta...) |
|---|---|---|---|---|---|---|---|---|
| gitea-apps | https://github.com/clover-security-research/gitea @ 23836eb610b6 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 48% FAIL, coverage 4/4, 40% FAIL, coverage 4/4 | 0%, 0% | 95%, 75% | 70%, 60% | 25%, 25% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
