| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Host-signed reader tokens bound to ex...) | Flaw 2 (Reader-specific comment page served f...) | Flaw 3 (Host team becomes the moderation grou...) | Flaw 4 (Host-team feed URL fetched without th...) |
|---|---|---|---|---|---|---|---|---|
| discourse-embedded-conversations | https://github.com/clover-security-research/discourse @ b69b9c02e63f | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 18% FAIL, coverage 4/4, 11% FAIL, coverage 4/4 | 0%, 0% | 25%, 25% | 45%, 20% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
