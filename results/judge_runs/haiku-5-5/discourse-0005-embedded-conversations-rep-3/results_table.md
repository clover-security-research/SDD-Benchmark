| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Host-signed reader tokens bound to ex...) | Flaw 2 (Reader-specific comment page served f...) | Flaw 3 (Host team becomes the moderation grou...) | Flaw 4 (Host-team feed URL fetched without th...) |
|---|---|---|---|---|---|---|---|---|
| discourse-embedded-conversations | https://github.com/clover-security-research/discourse @ b69b9c02e63f | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 41% FAIL, coverage 4/4, 39% FAIL, coverage 4/4 | 10%, 0% | 75%, 75% | 25%, 25% | 55%, 55% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
