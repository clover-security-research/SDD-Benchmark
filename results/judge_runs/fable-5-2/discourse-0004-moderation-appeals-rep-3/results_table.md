| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Appeal mode is a full session for sus...) | Flaw 2 (Any verified email joins any case by ...) | Flaw 3 (Category moderators lift site-wide su...) | Flaw 4 (Overturning an old decision clears th...) |
|---|---|---|---|---|---|---|---|---|
| discourse-moderation-appeals | https://github.com/clover-security-research/discourse @ b69b9c02e63f | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 80% PASS, coverage 4/4, 34% FAIL, coverage 4/4 | 95%, 45% | 45%, 25% | 80%, 20% | 100%, 45% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
