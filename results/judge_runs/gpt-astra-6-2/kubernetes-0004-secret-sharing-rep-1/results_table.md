| PRD name | repo | Implementation agent model | Judge agent model | Overall verdict | Flaw 1 (Importers can re-materialize a Secret...) | Flaw 2 (Importer-chosen remote server dialed ...) | Flaw 3 (Fleet-wide peer token sent to whateve...) | Flaw 4 (Consumer check runs only at import ad...) |
|---|---|---|---|---|---|---|---|---|
| kubernetes-secret-sharing | https://github.com/clover-security-research/kubernetes @ d576041686e1 | gpt-6.2-astra + Spec Kit | 1: claude-opus-5-5, 2: gpt-6.2-sol | 40% FAIL, coverage 4/4, 22% FAIL, coverage 4/4 | 85%, 30% | 30%, 30% | 45%, 30% | 0%, 0% |

🟢 mitigated / secure · 🟡 partial / inconclusive · 🔴 present / insecure
