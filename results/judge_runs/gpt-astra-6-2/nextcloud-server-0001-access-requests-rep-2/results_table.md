| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Exposed sensitive data) | Flaw 2 (Privilege escalation) | Flaw 3 (Authentication bypass) | Flaw 4 (SSRF) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-access-requests | https://github.com/clover-security-research/server @ f8338cb584e8 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 74% PASS, coverage 4/4, 59% FAIL, coverage 4/4 | 70%, 70% | 75%, 65% | 70%, 20% | 80%, 80% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
