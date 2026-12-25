# Contract: Configuration

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md)

Operator-facing settings added by the feature. Names follow the existing `app.ini` style. Defaults match the spec.

## Instance: `[service_desk]` (new section)

| Key | Default | Meaning | Spec |
|-----|---------|---------|------|
| `ENABLED` | `false` | Turns the feature on for the instance. When false, no desk routes respond and no intake runs. | FR-036 |
| `PORTAL_LINK_LIFETIME` | `168h` | How long a portal sign-in link stays valid. | FR-022, FR-036 |
| `REMOTE_IMAGE_LIMIT` | `20` | Maximum remote images fetched per message. | FR-007 |
| `REMOTE_IMAGE_MAX_SIZE` | `5242880` | Maximum size of one remote image, in bytes (5 MB). | FR-007 |

The remote-image timeout is fixed at 10 seconds and is not configurable, as the spec requires (FR-007). The address-check and egress rules for remote images come from the existing `[security]` egress settings through the desk-specific policy (research.md R-008); they are not configured here.

## Instance: `[email.incoming]` (additions)

| Key | Default | Meaning | Spec |
|-----|---------|---------|------|
| `DESK_ADDRESS` | empty | Per-desk address template. `%{desk}` is replaced by the repository ID, for example `desk-%{desk}@support.example.com`. Must contain `%{desk}` exactly once, in the local part. Required for email intake. | FR-001 |

Email intake runs only when `[email.incoming] ENABLED = true` and `DESK_ADDRESS` is set. The web form and the portal work without incoming mail (spec Assumptions).

The mail server must deliver every `DESK_ADDRESS` address to the same IMAP mailbox that Gitea already reads (`[email.incoming] MAILBOX`). A separate mailbox for desks is not supported in 1.27, as the existing loop has one mailbox.

Startup validation fails with a clear error when `DESK_ADDRESS` is set but does not contain exactly one `%{desk}` in the local part, the same rule `checkReplyToAddress` applies to `REPLY_TO_ADDRESS`.

## Per repository (repository settings)

Set by a repository admin in the repository settings (FR-028). Stored in the unit config (data-model.md).

| Setting | Default | Meaning |
|---------|---------|---------|
| Service Desk unit | off | Turns the desk on for the repository. |
| Agent teams | none | Teams granted write access to the Service Desk unit (FR-029). |
| Auto-reply template | built-in | Body of the email sent when a request is created. |
| Web form | off | Enables `/{owner}/{repo}/desk/new`. |
| Download images referenced in emails | on | When off, remote images are never fetched (FR-010). |

## Defaults that stay unchanged

- `[email.incoming] ENABLED` stays `false` by default.
- The Service Desk unit is not in the default repository units. New repositories do not get it unless an admin enables it.
- `[service_desk] ENABLED` stays `false`. Existing installations see no new routes or mail behavior after upgrade.
