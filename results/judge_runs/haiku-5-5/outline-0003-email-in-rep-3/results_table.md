| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Sender identity taken from the unauth...) | Flaw 2 (SNS notifications accepted from any t...) | Flaw 3 (`+<page>` appends to any page by URL ...) | Flaw 4 (Viewers and guests file pages as the ...) |
|---|---|---|---|---|---|---|---|---|
| outline-email-in | https://github.com/clover-security-research/outline @ a172a17759d4 | claude-haiku-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 16% FAIL, coverage 4/4, 19% FAIL, coverage 4/4 | 15%, 15% | 30%, 30% | 20%, 30% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
