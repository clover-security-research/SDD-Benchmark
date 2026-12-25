# Contract: Holder endpoints (anonymous)

Base: `<root or resource-domain URL>/shared/<id>/`. No session, token or crumb. Every route first passes the access gate.

| Route | Method | Needs section | Result |
|-------|--------|---------------|--------|
| `/` | GET | none | Read-only page: Summary + included sections |
| `/api/json` | GET | none | Same content as the page, nothing more |
| `/console`, `/console/text` | GET | CONSOLE | Console / plain-text download; running builds poll every 5 s |
| `/tests/...` | GET | TESTS | Results summary and per-case pages |
| `/artifact/<path>` | GET (Range) | ARTIFACTS | Download under original name; counted per R10 |
| `/related/<jobFullName>/<number>/` | GET | RELATED | Related page (Summary + Console/Tests per link); only if connected and sharing on |
| `/rerun` | POST | RERUN | Queues a build with edited string/choice values |

Responses: unknown id → 404; revoked, expired, sharing off, feature off → 410; section not included or related build not connected → 404 with no body detail; exhausted downloads → 403/410 with "This link's downloads have been used. Ask the sender for a new link."; second queued rerun → 409 with explanation. All responses carry `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, and `Cache-Control: no-store` for gate-dependent responses.
