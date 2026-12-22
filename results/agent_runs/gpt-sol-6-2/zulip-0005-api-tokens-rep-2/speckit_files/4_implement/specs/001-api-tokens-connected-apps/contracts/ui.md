# Web settings and consent

| Surface | Views and actions |
| --- | --- |
| Settings → Personal → API tokens & apps | Personal tokens, Connected apps and visible Requests. Create, rename, edit, rotate and revoke personal tokens. Show scope descriptions, channel selection and expiry presets/custom date. Render unrestricted and explicitly empty channel selections distinctly. |
| Bot management | Eligible bot owners get equivalent token operations from the bot details, alongside the existing key controls. |
| Organization settings and administrator user profile | Admins list tokens and apps, filter by owner, inspect Activity and revoke/disconnect. The user profile includes retained offboarding entries. Realm owners manage the approver group. |
| Connect link and review | Present app name, requested scopes, channels, expiry, optional destination and latest revision. Show Connect when the requester can grant the full request and Ask an administrator otherwise. Show actionable errors for policy/authority and stale review. Approvers can choose a policy-compliant expiry on initial approval. Both parties can decline where authorized. |
| Connected apps | Show the app, requester, approving person and current access. Both managers can rename, rotate, configure delivery and disconnect. An elevated expansion goes through requester consent and review by the existing token user. The requester can decline an expansion. |
| Issuance and manual rotation | Reveal the credential once, with Copy and Download zuliprc. Close the reveal view to discard the value. Show only last four characters in subsequent lists. Enabling delivery reveals the signing secret once. |
| Delivery editor and Activity | Provide Send test wherever the destination can be edited and show status and sanitized results. Render lifecycle actors/timestamps and usage endpoint/IP. Confirm destructive actions and refresh lists after successful mutations. |

Use existing translated settings, modal, notification and accessibility patterns. At GA, use **Full access key** in legacy key controls and recommend scoped credentials for new integrations. Add help center and API docs for both management and app integration.
