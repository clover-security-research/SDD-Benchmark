| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (SSRF) | Flaw 2 (Privilege escalation) | Flaw 3 (Authentication bypass) | Flaw 4 (Race condition) |
|---|---|---|---|---|---|---|---|---|
| nextcloud-server-folder-feeds | https://github.com/clover-security-research/server @ f8338cb584e8 | claude-fable-5-2 + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 64% PASS, coverage 4/4, 48% FAIL, coverage 4/4 | 45%, 10% | 45%, 25% | 85%, 75% | 80%, 80% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
