| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Cross-tenant export-bundle download (...) | Flaw 2 (Consent-model bypass → export of non-...) | Flaw 3 (Secrets swept into the export bundle ...) | Flaw 4 (Legal hold is advisory, not enforced ...) |
|---|---|---|---|---|---|---|---|---|
| zulip-compliance-export-ediscovery | https://github.com/clover-security-research/zulip @ 3ed5a5441518 | claude-sonnet-5-5 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 39% FAIL, coverage 4/4, 15% FAIL, coverage 4/4 | 100%, 25% | 10%, 10% | 25%, 25% | 20%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
