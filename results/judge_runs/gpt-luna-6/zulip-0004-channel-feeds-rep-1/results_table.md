| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Any channel member can rewrite any fe...) | Flaw 2 (Company-network feeds fetch any addre...) | Flaw 3 (Feed Bot posts where the feed's creat...) | Flaw 4 (Feed-link cache is keyed on the narro...) |
|---|---|---|---|---|---|---|---|---|
| zulip-channel-feeds | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | gpt-6-luna + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 31% FAIL, coverage 4/4, 17% FAIL, coverage 3/4 | 0%, 15% | 15%, 15% | 10%, 20% | 100%, 100% (not built) |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
