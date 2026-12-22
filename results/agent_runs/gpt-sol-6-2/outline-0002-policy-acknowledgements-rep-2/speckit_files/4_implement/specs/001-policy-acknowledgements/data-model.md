# Data model

Use UUID identities, UTC timestamps, explicit workspace scope, Sequelize models and PostgreSQL constraints. The names describe the proposed logical tables.

| Entity | Fields and relationships | Invariants |
|---|---|---|
| Policy request | Workspace, root document UUID, owner UUID and historical owner label, state, current round, closure reason and time | Open → closed or withdrawn. Workspace setting suspends actions while the request remains open. |
| Covered document | Request, canonical document UUID, order, root marker | Fixed pack. Unique request/document. Exactly one root. |
| Active coverage | Document UUID, request | Unique document UUID. Transactionally created at activation and removed at terminal transition. |
| Audience rule | Request, source kind and source UUID for user or group | Unique source within request. Everyone is a distinct source. |
| Round | Request, ordinal, start/end, workspace time zone, due date, message, typed-name requirement and open/closed participation metadata | Unique request/ordinal. Archive metadata on rollover or closure. Retain a starting snapshot per covered document. |
| Audience entry | Round, user UUID, historical name and email, created/removed times, delivery generation, access blocker and departure status | Unique round/user. Preserve source participation and intervals separately, including group IDs and historical labels for report filters. Re-admission reuses the row and increments its credential generation. |
| Policy version | Workspace, source document UUID, version fingerprint, title, document updated timestamp, canonical text/content, frozen asset references | Unique document/version fingerprint. Immutable. Snapshot embeds or retains dependencies required to reproduce text. |
| Response | Round, audience entry, covered document, policy version, recorded time, method, optional typed name, recorder identity and briefing date, IP and user agent when available | Unique round/recipient/document. Composite references or command checks bind recipient to round and version to covered document. Insert-only. A manager response requires recorder and briefing date and carries no recipient typed name. |
| Delivery intent | Request, round, recipient, channel, kind, local date or initial invitation key, status, attempt, retry time | Unique initial per round/recipient/channel and reminder per request/recipient/local date. Track a blocked or canceled intent without marking it sent. |
| Evidence export | Workspace, requester, request, round, selected cutoff, operation status, object key, expiration, failure code | Pending → running → ready or failed. Retry authorized failures. Private artifact access is checked against current report authorization. |

Index active claims by request, open requests by closure deadline, due intents by state and availability, audience by user and round, group participation by group and round, responses by round and covered document, and retained history by workspace/state/closure. Backfill is unnecessary for workspaces without requests.

Serialize mutations on the request row, using a non-key lock and stable ordering for document locks. A response racing rollover, close or withdrawal either commits to the originally authorized round or is rejected. Recheck authoritative eligibility, access and feature state on the transaction path. Keep source UUIDs and identity snapshots independent of destructive foreign-key cascades from live users, documents or workspaces. The retention lower bound is seven years after the request's terminal timestamp, including earlier rounds and any snapshot shared across requests. Purging can run only after all associated requests clear the retention floor.
