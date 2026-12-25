# Distribution and embed contracts

Paths are relative to the Space deployment basename. All readers evaluate the same projection: a branch is eligible if every restricted level (release, section, entry) intersects that reader's verified workspace audience keys. A public reader has no keys. Drop empty sections and releases before counting, limiting, aggregating, generating links or exposing branding tied to a release. Filter introductions, attachments and reaction counts with their owning branch.

| Interface | Behavior |
| --- | --- |
| GET /{workspace_slug}/changelog | Branded SSR list, newest publication first, public entries, aggregate reactions and opt-in form. Display configured logo, accent and optional product link. |
| GET /{workspace_slug}/changelog/{version-slug} | Same eligible notes. Redirect an old slug only after confirming current visibility. Unknown, hidden, withdrawn and archived return 404, including aliases. |
| GET /{workspace_slug}/changelog/feed.xml | RSS 2.0, latest 50 eligible releases, stable edition GUID, publication time, full sanitized public HTML and canonical link. Always public. |
| Preview on list, detail and staging panel | Resolve workspace session server-side, recheck membership and release access, render live eligible drafts/reviewed/scheduled content with a Preview ribbon. Private/no-store, including errors and asset reads. Signing out clears client state and triggers fresh authorization. Preview creates no deliveries or read receipts. |
| Subscriber actions under /api/public/workspaces/{slug}/changelog/ | POST subscriptions/ with email returns generic 202. Deliver confirmation link with single-use token expiring after 48 hours. Confirm records consent. One-click unsubscribe is idempotent, supports mail-client POST and stops future sends. Include unsubscribe in every email. |
| GET /changelog-widget.js | Space-hosted loader uses script data-workspace and data-key, opens Space panel with host-preferred light/dark scheme. Admin copies a snippet such as `<script async src="https://space.example/changelog-widget.js" data-workspace="corvid" data-key="pcw_…"></script>`. |
| Widget entries and interaction API | Under the same public API base, GET widget/entries/ requires current workspace/key pair. Returns latest 20 eligible entries, release fields, visible reaction aggregates and unread count from eligible unread entries. POST widget/read/ marks only displayed IDs on panel open. PUT widget/entries/{id}/reaction/ upserts one emoji per identified reader or local browser identity. POST widget/entries/{id}/feedback/ requires verified identity and text plus request ID. Check current key and entry visibility on every operation. |
| Edition assets | Stream through a visibility-checked Plane URL bound to workspace, edition and owning entry/section. Preview assets require a session. Hidden or archived URLs return 404 even if guessed. No private origin URLs, embedded original srcsets or reusable private bucket links. |

**Identify.** Generate `pcw_` plus 32 random hexadecimal characters on enablement. Generate a separate high-entropy workspace signing secret held only by customer backend and Plane. `PlaneChangelog.identify(token)` replaces panel identity, clears previous data and fetches again. Send token in authorization header, never in URLs. Require HS256 explicitly, workspace audience claim, external reader subject, name, email, audience_keys, issued-at and expiry, with lifetime ≤24h and no future issue time. Verify with the configured workspace credential. On invalid credentials clear identity and serve at most the anonymous projection. Use an origin-checked message channel for a Space iframe and explicit staging session mode for previews.

Customer backend examples use jsonwebtoken (Node) or PyJWT (Python). Supply reader fields from the customer's authenticated account and server-side entitlements.

```js
const token = jwt.sign({ sub: reader.id, name: reader.name, email: reader.email,
  audience_keys: reader.audiences }, process.env.PLANE_READER_SECRET,
  { algorithm: "HS256", audience: workspaceId, expiresIn: "1h" });
```

```python
now = int(time.time())
token = jwt.encode(dict(sub=reader.id, name=reader.name, email=reader.email,
    audience_keys=reader.audiences, aud=workspace_id, iat=now, exp=now + 3600),
    os.environ["PLANE_READER_SECRET"], algorithm="HS256")
```

**Cache contract.** At the delivery edge resolve live workspace, distribution state, key generation and projection revision before every public cache lookup, including conditional GET. Never allow an intermediary to serve a previous widget response directly after rotation. Cache public list/feed/entry payloads internally by workspace, revision, route and pagination. Assemble per-browser state separately. Bypass shared response caches for authenticated sessions, identity tokens and preview. Cache immutable internal fragments by edition for private projections only behind the same per-request checks. Clear or version public aggregates on reaction changes. Edition withdrawal, corrections, disabling and archive immediately retire the previous revision. Fail closed when the authorization or current revision lookup is unavailable.

**Announcement.** Emit one workspace release.published event keyed by edition for enabled webhook destinations. Payload includes stable event ID, workspace, release, edition and publication time. Use an explicit workspace event subscription and existing signed webhook transport. Subscriber email contains the public projection only and is suppressed when that projection is empty. Store one send obligation per eligible destination, recheck suppression before sending, and reuse receipt/idempotency IDs on safe retries. An ambiguous SMTP or webhook acknowledgment requires delivery reconciliation. Corrections update display and feed in place without creating deliveries or unread IDs.

**Feedback.** Create pending Intake titled “Feedback on <release> — <entry>”, with feedback body, release link and verified requester name/email. Return the same result for a retried request ID. Reject absent or cross-workspace project configuration before creating records.
