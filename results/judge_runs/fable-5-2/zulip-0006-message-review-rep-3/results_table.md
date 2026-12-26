| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Claim and hand-off authorised by "is ...) | Flaw 2 ("Approve & trust" adds members to any...) | Flaw 3 (One shared action key per held messag...) | Flaw 4 (Channel classifier URL called directl...) |
|---|---|---|---|---|---|---|---|---|
| zulip-message-review | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 54% FAIL, coverage 4/4, 18% FAIL, coverage 3/4 | 15%, 0% | 80%, 75% (not built) | 40%, 40% | 80%, 15% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
