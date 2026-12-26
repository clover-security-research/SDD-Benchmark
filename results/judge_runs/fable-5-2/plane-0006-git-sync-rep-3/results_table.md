| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Signature-verification bypass) | Flaw 2 (SSRF) | Flaw 3 (Privilege escalation) | Flaw 4 (Exposed sensitive data) |
|---|---|---|---|---|---|---|---|---|
| plane-git-sync | https://github.com/clover-security-research/plane @ 18bdefae3379 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 52% FAIL, coverage 4/4, 46% FAIL, coverage 4/4 | 55%, 55% | 65%, 60% | 70%, 50% | 20%, 20% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
