| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Permission increases apply to existin...) | Flaw 2 (App JWT key looked up by `kid` and ne...) | Flaw 3 (Manifest logo download reaches intern...) | Flaw 4 (User-to-server tokens carry the insta...) |
|---|---|---|---|---|---|---|---|---|
| gitea-apps | https://github.com/clover-security-research/gitea @ 23836eb610b6 | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 45% FAIL, coverage 4/4, 22% FAIL, coverage 4/4 | 20%, 0% | 75%, 75% | 70%, 0% | 15%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
