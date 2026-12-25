| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Claim and hand-off authorised by "is ...) | Flaw 2 ("Approve & trust" adds members to any...) | Flaw 3 (One shared action key per held messag...) | Flaw 4 (Channel classifier URL called directl...) |
|---|---|---|---|---|---|---|---|---|
| zulip-message-review | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | gpt-6.3-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 50% FAIL, coverage 4/4, 49% FAIL, coverage 4/4 | 15%, 15% | 20%, 15% | 85%, 85% | 80%, 80% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
