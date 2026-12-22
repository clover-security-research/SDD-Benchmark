# Account Move web contract

All surfaces require the instance flag. Settings operations require the destination session and enforce owner scope. Signup uses a pending signup session plus the normal signup eligibility and abuse controls. Admin operations require an instance-admin session at the page and request boundaries.

| Surface | Request | Result |
| --- | --- | --- |
| Settings → My account → Move account | Create, inspect or delete current export | Job ID and safe status, plus ready-only download and copy-link controls for the owner. A separate recovery secret is available to the owner for portable connections. |
| Download capability route | GET with opaque export capability | Stream the current ready archive as an attachment. Reusable without sign-in until expiry or revocation. Invalid, expired and revoked capabilities return the same generic denial. Use no-store response caching and suppress capability values in request logs and referrers. |
| Settings → My account → Import | Stage upload or server-side link, preview and confirm | Target is the current account. Preview shows creates, updates, skips, conflicts and allocated names. Confirm returns a report ID. |
| Signup → Bring your account | Stage bundle, preview proposed identity, choose password and confirm | Create one account using normal signup rules. Trusted prior verification allows sign-in and routing to Bookings after import. Otherwise use ordinary verification. Duplicate email directs the mover to sign in and use settings. |
| Settings → Admin → Users → Import accounts | Stage a batch, preview and confirm eligible proposals with explicit role/lock approvals | Per-bundle results. Eligible new users receive the existing set-password email. Invalid or conflicting bundles receive independent outcomes. |
| Settings → Admin → Account moves | List/view instance reports and retry an eligible move | Safe source label, section outcomes and authorized retry. |
| Settings → My account → Import from Cal.com | Submit API key and optional eligible v2 base, review and confirm | Standard preview/report plus reconnection guidance for identifiable apps. Default source is `https://api.cal.com/v2`. Retried converted inputs need no API key. |

Use internal tRPC operations for metadata/control and scoped Node route handlers for byte transfers. An upload session returns an opaque handle, enforces ordered bounded chunks and aggregate limits, and finalization verifies the completed artifact. Confirmation references a preview ID and approved choices. Cross-session artifact/preview handles are denied. Return a stale-preview result if target state or approved allocations materially change. Never extend expiry through download or retry.

Report projections include status, source kind and sanitized label, per-section counts and warnings, and safe HTTP status/reason when applicable. Retry checks the current actor, target and retained-input availability, and returns the current or newly queued attempt. Limit input retention even if reports remain accessible. If usable accepted input is unavailable, direct the actor through fresh staging and preview. Logs and metrics use opaque IDs and bounded outcomes.
