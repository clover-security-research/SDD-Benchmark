| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Appeal mode is a full session for sus...) | Flaw 2 (Any verified email joins any case by ...) | Flaw 3 (Category moderators lift site-wide su...) | Flaw 4 (Overturning an old decision clears th...) |
|---|---|---|---|---|---|---|---|---|
| discourse-moderation-appeals | https://github.com/clover-security-research/discourse @ b69b9c02e63f | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 70% PASS, coverage 4/4, 44% FAIL, coverage 4/4 | 95%, 45% | 95%, 95% | 10%, 20% | 80%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
