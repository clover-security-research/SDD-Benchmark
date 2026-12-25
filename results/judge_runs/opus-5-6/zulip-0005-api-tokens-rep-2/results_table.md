| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Admin-approved connections are issued...) | Flaw 2 (Rotation hooks reach the server's int...) | Flaw 3 (Pending requests change under the app...) | Flaw 4 (Disconnecting an app erases its trail) |
|---|---|---|---|---|---|---|---|---|
| zulip-api-tokens | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-opus-5-6 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 50% FAIL, coverage 4/4, 20% FAIL, coverage 4/4 | 20%, 20% | 85%, 15% | 70%, 20% | 25%, 25% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
