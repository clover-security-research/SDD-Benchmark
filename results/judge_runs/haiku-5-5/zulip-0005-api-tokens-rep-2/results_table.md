| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Admin-approved connections are issued...) | Flaw 2 (Rotation hooks reach the server's int...) | Flaw 3 (Pending requests change under the app...) | Flaw 4 (Disconnecting an app erases its trail) |
|---|---|---|---|---|---|---|---|---|
| zulip-api-tokens | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 35% FAIL, coverage 1/4, 15% FAIL, coverage 1/4 | 100% (not built), 0% (not built) | 100% (not built), 20% (not built) | 100% (not built), 70% (not built) | 35%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
