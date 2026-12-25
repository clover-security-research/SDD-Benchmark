# Contract: Public routes

| Route | Purpose | Notes |
|---|---|---|
| `GET /[user]/packs/[slug]` | Sales page | 404 if archived or flag off; lists covered event types grouped by host |
| `POST packs.startCheckout` (tRPC public) | `{ packId, name, email }` → `{ checkoutUrl }` | enforces per-email limit; creates `PENDING_PAYMENT` purchase with price snapshot; rate limited |
| `GET /[user]` Packs tab | Profile tab | hides archived at once |
| `GET /pack/manage/[code]` | Manage pack | buyer only; `noindex`, `Referrer-Policy: no-referrer` |
| `packs.manage.addMember` / `removeMember` | by manage code | max 5; no email sent |
| `GET /api/cron/packs` | expiring reminders, reconciliation, purge of proofs | protected like other crons (`CRON_API_KEY`) |
