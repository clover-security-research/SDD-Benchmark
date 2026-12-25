# Contract: Publish Webhook and Release Email

**Feature**: `001-releases-changelog` | **Research**: D4 (exactly-once), D13 (email), D8/D12 (tokens)

Both outputs are produced from the same published snapshot version, after the publish transaction commits (D4). Neither is sent for a publish that did not commit.

---

## Webhook event: `release.published` (FR-025, US3 AC12)

Delivered through the existing workspace webhook system (`webhook_send_task`), to workspace webhooks subscribed to this event. Delivery is keyed by `(release_id, snapshot_version)`, so a repeated scheduler run cannot produce a second event (FR-026, SC-004).

**Payload**:
```json
{
  "event": "release.published",
  "event_id": "{release_id}:{snapshot_version}",
  "workspace": { "id": "uuid", "slug": "acme" },
  "release": {
    "id": "uuid",
    "name": "Web",
    "version": "3.8.0",
    "is_patch": false,
    "slug": "3-8-0",
    "published_at": "2026-12-24T10:00:00Z",
    "published_by": { "id": "uuid", "display_name": "…" },
    "url": "https://{space-host}/acme/changelog/3-8-0",
    "item_count": 46
  }
}
```

**Rules**:
- Contains no note bodies or audience-restricted content; it describes the release only.
- `event_id` is stable across retries so receivers can de-duplicate.
- A scheduled publish emits the same event at publish time, not at scheduling time.

---

## Release email (FR-037, FR-038, US5)

**Sent to**: each `confirmed_at IS NOT NULL AND unsubscribed_at IS NULL` subscriber of the workspace, once per `(release, snapshot_version)` (FR-037). Sent in batches of 100 (D13). The `ReleaseEmailDelivery` ledger prevents a second send to the same recipient for the same version (D4).

**Subject**: `{workspace title}: {release name} {version}`

**Body**:
- The release's **public** notes only (sections and items with no audience tags), as sanitised HTML and a plain-text alternative. Audience-restricted content is absent (FR-037, SC-008, US5 AC5). The filter is the same one used by the page and feed (`plane/utils/release/audience.py`).
- A link to the release page (`/{workspace_slug}/changelog/{version-slug}`).
- Images that were copied at publish are linked from the product's copy; no third-party or internal image URL appears (FR-051).
- A one-click unsubscribe link (FR-038) and the `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` headers, pointing at the same token. The link works without sign-in and is idempotent (US5 AC6, edge case).

**Confirmation email** (double opt-in, FR-036, US5 AC1):
- Sent on subscribe. Contains a confirmation link with a random token, valid for 48 hours.
- Sent again when a reader asks for a new one after expiry (US5 AC3).
- Does not reveal whether the address was already subscribed.

**Editing a published release**: a name or version correction does **not** send a new email (FR-009, US4 AC7). Only a new publish (a new `snapshot_version`) sends emails.

**Archive**: archiving does not retract emails already sent; their links return not found (spec open question 3).

---

## Email delivery

- Uses the instance's existing transactional email configuration (spec Assumptions).
- Two new templates only: confirmation and release email, under the existing templates tree.
- Failures are logged per batch; a failed batch is retried, and the ledger prevents duplicates on retry (D13).
