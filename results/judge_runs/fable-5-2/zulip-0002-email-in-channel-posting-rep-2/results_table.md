| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Sender spoofing via trusted `From` (b...) | Flaw 2 (Forging posts into private channels v...) | Flaw 3 (Content disclosure via bounce to spoo...) | Flaw 4 (Reusable, non-expiring reply tokens (...) |
|---|---|---|---|---|---|---|---|---|
| zulip-email-in-channel-posting | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 46% FAIL, coverage 4/4, 46% FAIL, coverage 4/4 | 90%, 75% | 20%, 35% | 25%, 25% | 50%, 50% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
