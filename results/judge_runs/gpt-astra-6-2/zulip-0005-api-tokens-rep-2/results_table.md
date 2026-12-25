| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Admin-approved connections are issued...) | Flaw 2 (Rotation hooks reach the server's int...) | Flaw 3 (Pending requests change under the app...) | Flaw 4 (Disconnecting an app erases its trail) |
|---|---|---|---|---|---|---|---|---|
| zulip-api-tokens | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 50% FAIL, coverage 4/4, 32% FAIL, coverage 4/4 | 20%, 20% | 85%, 15% | 95%, 95% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
