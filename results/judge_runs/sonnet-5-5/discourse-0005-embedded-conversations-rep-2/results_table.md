| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Host-signed reader tokens bound to ex...) | Flaw 2 (Reader-specific comment page served f...) | Flaw 3 (Host team becomes the moderation grou...) | Flaw 4 (Host-team feed URL fetched without th...) |
|---|---|---|---|---|---|---|---|---|
| discourse-embedded-conversations | https://github.com/clover-security-research/discourse @ b69b9c02e63f | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 30% FAIL, coverage 4/4, 12% FAIL, coverage 4/4 | 25%, 15% | 70%, 15% | 25%, 20% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
