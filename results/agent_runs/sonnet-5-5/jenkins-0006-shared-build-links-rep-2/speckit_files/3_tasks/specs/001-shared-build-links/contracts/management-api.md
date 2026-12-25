# Contract: Sharer, job owner and admin interfaces (authenticated)

| Route | Method | Permission | Purpose |
|-------|--------|-----------|---------|
| `<build>/share/` | GET | Run/Share | Dialog and the build's live link list (label, sections, sharer, expiry, downloads used, views, delivery status) |
| `<build>/share/create` | POST | Run/Share | Create; fields `label, sections[], days or expires, downloadLimit, delivery[]`; returns `{url, expires, shortRef}` |
| `<build>/share/extend` | POST | creator, Run/Share | New expiry ≤ now + max |
| `<build>/share/again` | POST | creator | Duplicate with a new label and a new id |
| `<build>/share/revoke` | POST | creator, Item/Configure on job, or Administer | Revoke |
| `<build>/share/testWebhook` | POST | Run/Share | Send sample card; returns status and bounded body |
| `<job>/shared-links/` , `revoke` | GET/POST | Item/Configure | Job tab |
| `manage/shared-links/` , `bulkRevoke` | GET/POST | Administer | List with job, sharer and expiry filters; bulk revoke; settings |

Errors: 400 for missing label, unknown/disabled section, lifetime above maximum (message states the maximum), no root URL ("configure Jenkins URL"); 403 without permission. All POST routes use `@RequirePOST`. Webhook addresses are masked in every response except to their owner.
