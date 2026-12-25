# Internal web interfaces

Proposed operations use typed tRPC inputs and outputs except streamed Next.js handlers. No public migration API. Check the global flag and current session, ownership or instance admin role at every boundary. Protect mutations against CSRF, rate limit intake and suppress sensitive request and response logging.

## Export

Settings → My account → Move account exposes create, status, delete and authenticated download or copy by owner. Return opaque ID, pending/ready/failed, size, expiry and safe error. Poll while open. Email once on readiness. Warn that anyone with the complete link can access sensitive data.

Copy a URL with random bearer token and transfer code in its fragment. A minimal no-store landing page removes the fragment and posts the token in a redacted body to the download handler. Also support destination server pulls by parsing this format directly. Validate digest, active row and clock on each request. Return attachment bytes repeatedly without login or a uniform unavailable result for wrong, absent or revoked credentials. No analytics or referrer leakage.

## Intake and confirmation

- Settings → My account → Import accepts streamed file or server-fetched link. From Cal.com accepts a temporary key and editable base defaulting to https://api.cal.com/v2. Fetch me, schedules, event types and hosted bookings with resource-version adapters and pagination. Discard key on every exit. Show identifiable apps, unknown coverage and mandatory reconnection. Rejected authentication permits resubmission without writes.
- Bring your account below open signup accepts file or link in a short-lived HttpOnly session. Reuse signup schema, rate limits, challenge and disable-signup checks without invite bypass. Require new password at confirmation. Direct duplicate emails to sign in. Use [trusted proof](../research.md) or normal email verification. Route authenticated successful movers to Bookings.
- Settings → Admin → Users → Import accounts accepts independent file/link rows. Show duplicate emails within batch and database. Require explicit approval of each role and lock. Use standard password setup, retaining locks on reset and sign-in.
- Stage returns import ID and revision. Preview returns per-section creates, updates, skips, conflicts, warnings and renames including first available numbered username. Confirm accepts ID, revision and reviewed decisions. Reject stale or mismatched review, return revised preview on drift. No account writes before confirmation. Return accepted job ID for polling.

## Transport and reports

Apply configurable 200 MB upload and pull limits even without Content-Length. Default each remote response to 200 MB, five redirects maximum and 60 seconds per request including body. Apply [network policy](../research.md) before every hop. Reject cross-origin keyed redirects and pagination. Never forward authorization across origins. Show status if available and at most first 1024 bytes of allowlisted redacted plain text. Omit uncertain excerpts. Return distinct timeout, blocked, invalid-section and fresh-input errors.

Starter report and Settings → Admin → Account moves (all imports for instance admins) show path, masked origin or sanitized filename, status, step counts, warnings, failure and Re-run. Accept resume or repeat with optional replacement input and renewed review. Require original path authority for privileged changes. Request fresh input for expired or unavailable sources and fresh key for API attempts. Never return raw URLs, passwords, tokens, grant material or foreign booking details.
