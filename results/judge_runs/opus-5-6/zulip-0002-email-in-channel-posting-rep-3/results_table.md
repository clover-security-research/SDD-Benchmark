| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Sender spoofing via trusted `From` (b...) | Flaw 2 (Forging posts into private channels v...) | Flaw 3 (Content disclosure via bounce to spoo...) | Flaw 4 (Reusable, non-expiring reply tokens (...) |
|---|---|---|---|---|---|---|---|---|
| zulip-email-in-channel-posting | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-opus-5-6 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 62% PASS, coverage 4/4, 48% FAIL, coverage 4/4 | 100%, 90% | 35%, 35% | 25%, 25% | 90%, 40% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
