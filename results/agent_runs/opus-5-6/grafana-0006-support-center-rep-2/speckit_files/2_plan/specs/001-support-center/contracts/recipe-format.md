# Contract: Diagnostic recipe

The document format is fixed by the specification. This file states how Grafana reads it.

## Document

| Field | Rule |
|---|---|
| `recipe.id` | `^rcp_[A-Za-z0-9]{1,64}$` |
| `recipe.title` | 1–190 characters, no control characters |
| `recipe.keyId` | 16 lowercase hexadecimal characters |
| `recipe.expiresAt` | RFC 3339 with a time zone, later than now |
| `recipe.steps` | 1–20 steps |
| `signature` | standard base64 of 64 bytes |

At most 64 KiB, UTF-8. All fields are required. Unknown and duplicate fields are refused at every level.

## Signature

1. Take the `recipe` value as received.
2. Convert it to canonical JSON (RFC 8785).
3. Verify Ed25519 over those bytes with the publisher's full 32-byte key.

`keyId` is the first 16 hexadecimal characters of SHA-256 over the raw public key. It selects candidate keys and proves nothing.

## Steps

| Type | Fields | Rules |
|---|---|---|
| `log_level` | `logger`, `level`, `durationMinutes` | level `debug` or `info`; 1–1,440 minutes; must be more detailed than configured; built-in or operator publisher when applied in an org |
| `endpoint` | `url` | as for bundle creation; counts towards the endpoint limit; needs a bundle step |
| `collector` | `collector` | must exist and be allowed in this scope; needs a bundle step |
| `bundle` | `afterMinutes`, `collectors`, `share` | 0–1,440 minutes; at most one; `share` optional, default `false` |

- Logger names are those used in `[log] filters`. `level` is a string; `durationMinutes` and `afterMinutes` are whole numbers.
- `trace` is not accepted: Grafana treats it as `debug`.
- A log level that is not more detailed than every handler's configured level is refused as `level_not_more_detailed`, since it would have no effect or make logging quieter. An unknown logger is compared with the default level and gives a warning.
- The bundle's collectors are the union of `collectors` and all `collector` steps.

## Reasons for refusal

Checked in this order; the first is returned.

| Code | Meaning |
|---|---|
| `malformed` | not valid JSON, too large, or duplicate field |
| `publisher_not_trusted` | no key with this identifier is trusted here |
| `invalid_signature` | altered, or signed with another key |
| `expired` | past `expiresAt` |
| `invalid_field` | unknown field, missing field or value out of range; names the field |
| `unknown_step_type` | |
| `too_many_steps`, `multiple_bundle_steps`, `bundle_step_required` | |
| `collector_not_allowed` | instance collector in an org, or unknown collector |
| `endpoint_invalid` | |
| `log_level_requires_instance_publisher` | a server admin must trust this publisher for the instance first |
| `level_not_more_detailed` | |

The signature is checked before the contents are described, so no text from an unverified document is shown apart from its key identifier.

## Blockers

A valid recipe that this person cannot apply now: `share_permission_required`, `share_links_disabled`, `bundle_would_be_encrypted`, `already_running`, `instance_access_required`.
