# Channel Feeds: Data Model

## Organization feed

One organization-owned subscription to one external source.

| Field | Type / relationship | Rules |
| --- | --- | --- |
| `realm` | Foreign key to `Realm` | Required; the organization that owns the subscription. |
| `creator` | Nullable foreign key to `UserProfile` | Keep feed operation independent of the creator. Use `SET_NULL` on user deletion and preserve a display-name snapshot for attribution. |
| `name` | Bounded text | Required; defaults to source title. |
| `url` | URL text | Required; HTTP or HTTPS only. Do not accept embedded URL credentials. |
| `stream` | Foreign key to destination `Stream` | Required and must belong to `realm`. |
| `topic_template` | Bounded text | Required; default from source title; support `{feed}` and `{author}` placeholders only. |
| `interval_minutes` | Small integer | One of 5, 15, 30, or 60; default 15. |
| `auth_type` | Enum: none, basic, custom header | Must match the non-secret credential fields. |
| `auth_username`, `auth_header_name` | Nullable text | Basic username or custom header name; never contain the secret value. |
| `auth_secret_ciphertext`, `auth_key_version` | Nullable encrypted value and key version | Encrypt before persistence; never serialize to APIs, logs, audit events, or OPML. A new secret is required to replace it. |
| `company_network` | Boolean | Only organization owners/admins can set or clear it; changes are audited and shown in channel feed settings. |
| `state` | Enum: active, paused | Only active feeds are scheduled. Seven days of continued failures transitions to paused. |
| `created_at`, `updated_at` | UTC timestamps | Set by server actions. |
| `next_fetch_at` | Nullable UTC timestamp, indexed | Due time for active feeds. |
| `fetch_lease_expires_at` | Nullable UTC timestamp | Prevent concurrent polling of the same feed; expired leases can be reclaimed. |
| `last_fetch_at`, `last_fetch_status` | Nullable timestamp and bounded status | Drives health display and organization feed listing. |
| `consecutive_failures`, `failure_started_at` | Integer and nullable timestamp | Reset on success; at three failures post/update one notice; after seven days pause. |
| `last_error_status`, `last_error_excerpt` | Nullable bounded status and text | Response body excerpt capped at 500 characters; redact credentials and avoid logging full feed URLs. |
| `failure_notice_message` | Nullable foreign key to `Message` | Edit the existing topic notice after continued failures instead of posting repeated notices. |

**Invariants**: creator membership, role, or active status does not gate
polling. All channel changes preserve the feed's database identity. Moving a
feed to another stream or changing its URL does not remove item history. Feed
posting and status notices use ordinary message actions with the organization's
notification system bot as sender, not the creator. Feed membership and edit
permissions are checked against the current creator, channel subscribers, and
organization administrators on each management action.

## Feed item

One externally observed entry used for idempotency and message association.

| Field | Type / relationship | Rules |
| --- | --- | --- |
| `feed` | Foreign key to organization feed | Required. |
| `item_key_hash` | Fixed-length digest | SHA-256 of the stable source identifier, or the normalized item link when no identifier exists. Unique with `feed`. |
| `message` | Nullable foreign key to `Message` | The Zulip message created for this item; null for items only marked as initially seen or skipped. Set null if a message is deleted. |
| `first_seen_at` | UTC timestamp | Used for auditing and processing. |

**Validation and transitions**: An item with neither identifier nor link is
skipped and is not assigned a synthetic key that could cause repeat posts. On
initial save, all entries present in the fetched response are inserted as
seen, while only its three newest entries create messages. On later polls,
insert only new keys; create messages for up to ten items and one overflow
summary if more remain.

## View feed link

One stable, reader-facing link to a saved Zulip view.

| Field | Type / relationship | Rules |
| --- | --- | --- |
| `realm` | Foreign key to `Realm` | Required. |
| `access_type` | Enum: personal, public | Explicitly distinguishes personal capabilities from public identifiers; a null owner never implies public access without this field. |
| `owner` | Nullable foreign key to `UserProfile` | Required for personal links and cascades on hard deletion; null for public links. A personal link is rejected when its owner is inactive. |
| `route_id` | Random opaque identifier | Stable view-link path component. It is an identifier, not sufficient authorization for a personal link. |
| `credential_digest`, `credential_ciphertext`, `credential_key_version` | Nullable digest and encrypted secret | Required for personal links; permits validation and repeat copying without storing a plaintext bearer secret. Null for public links. Rotate/delete on reset. |
| `view_kind` | Enum | Channel, topic, mentions, starred, direct message, group direct message, or search. |
| `view_spec` | JSON object with canonical selectors | Stores stable channel/recipient identifiers and topic names/search selectors. Topic rename/move actions update affected link selectors in the same transaction. The reader request cannot override it. |
| `created_at`, `revoked_at` | UTC timestamps | Personal reset revokes or deletes all owner links. |

**Invariants**: A personal link is minted only after the owner can open the
requested view. It remains scoped to that saved view through ordinary
subscription and profile changes, but not owner deactivation or reset. A
web-public view link is an unauthenticated public identifier and can be served
only while its channel/topic remains web-public. Private channel/topic links
always require a personal capability. Message content is read from current
`Message` records, so edits appear and deleted messages disappear.

Zulip does not currently store topics as first-class model rows with permanent
IDs. To keep topic links stable, the topic rename/move action path must rewrite
matching topic selectors, including selectors inside saved searches, as part
of the same database transaction that changes the messages.

## Feed access policy

Store an organization-level user-group setting on `Realm` identifying who can
create channel feeds. Default it to the all-members group. Owners and
administrators can change the setting and manage feeds across channels;
channel subscribers can maintain feeds posting to their channel. Audit policy
changes with Zulip's existing organization audit-history mechanism.

## Existing data deliberately reused

- `Realm`, `Stream`, `UserProfile`, and `Message` remain the canonical
  organization, channel, user, and message records.
- Existing narrow parsing and message-fetch machinery resolves normal and
  web-public views. The saved view grant is the only extra access path for a
  personal feed, and it cannot broaden beyond the persisted view.
- Existing message edit/delete behavior is reflected at read time; no
  duplicate content store is added for outbound feeds.
- Organization audit history records feed lifecycle, network designation, and
  personal-link reset events without including authentication secrets or
  personal feed URLs.

## General availability portability

OPML is a transport format, not a runtime model. Export serializes feed name,
URL, destination channel name, topic, interval, auth type, and non-secret
authentication metadata. Import validates each entry, resolves channels by
name, uses the administrator-selected fallback for unmatched channels, and
requires secrets to be re-entered. Duplicate sources within one import map to
existing feed identity/history rather than creating duplicate posters.
