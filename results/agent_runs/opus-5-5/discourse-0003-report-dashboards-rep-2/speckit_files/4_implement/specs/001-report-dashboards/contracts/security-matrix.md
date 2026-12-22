# Contract: Permission and Data-Exposure Matrix

This matrix is the basis for the request-spec role matrix (research R-20). ✓ = allowed, ✗ = 403, — = 404 (not visible).

| Action | Anonymous | Non-member | Member | Report manager (appointed) | Group owner | Admin |
|---|---|---|---|---|---|---|
| View dashboard (ok tiles only) | — | — | ✓ | ✓ (all tiles + status) | ✓ | ✓ |
| Add / edit / remove / move tile | — | — | ✗ | ✓ | ✓ | ✓ |
| Use a report not shared with this group | — | — | ✗ | ✗ (422) | ✗ (422) | ✗ (422)* |
| Refresh now (1 per min per tile) | — | — | ✗ | ✓ | ✓ | ✓ |
| Subscribe self | — | — | ✓ | ✓ | ✓ | ✓ |
| Subscribe others / add emails | — | — | ✗ | ✓ | ✓ | ✓ |
| See or edit all group subscriptions | — | — | ✗ (own only) | ✓ | ✓ | ✓ |
| Appoint / remove report managers | — | — | ✗ | ✗ | ✓ | ✓ |
| Create or revoke share link, toggle embed, regenerate key | — | — | ✗ | ✓ | ✓ | ✓ |
| Export | — | — | ✗ | ✓ | ✓ | ✓ |
| Import (all reports match) | — | — | ✗ | ✓ | ✓ | ✓ |
| Import creating reports | — | — | ✗ | ✗ (blocked, request admins) | ✗ (blocked) | ✓ |
| Create, modify or share a report (any path in this feature) | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ (admin import only) |

\* Admins also cannot place a report on a group's dashboard unless it is shared with that group. To do so they share the report first, using the existing admin UI. This keeps one rule for everyone (FR-007).

## Data visibility per surface

| Surface | Tile gate | Owner gate | Related-object cards filtered as |
|---|---|---|---|
| Dashboard | `TileAuthority == ok` | tile creator | the signed-in viewer |
| PM delivery | same | tile creator; subscription creator for non-self recipients | the recipient |
| Email delivery | same + public sharing on | tile creator + subscription creator | anonymous |
| Share link / CSV | same + public sharing on + link active | tile creator + link creator | anonymous |
| Embed | same + public sharing on + embed enabled + referrer approved (if sent) | tile creator + embed owner | anonymous |

## Secrets

| Secret | Entropy | Stored as | Re-displayable | Rotation |
|---|---|---|---|---|
| Share key | 256-bit HMAC output | nonce + SHA-256 digest | yes (to RMs) | revoke and create a new link |
| Embed key | 256-bit | nonce + digest | yes (to RMs) | **Regenerate** (FR-037) |
| Manage key | 256-bit | nonce + digest | in each delivery only | never (FR-023); unsubscribe deletes it |

Keys never appear in GroupHistory, logs (`Rails.application.config.filter_parameters += [:key]` for these controllers) or outbound referrers (`Referrer-Policy: no-referrer`).
