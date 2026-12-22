# Workspace Management Contract

Use Outline’s validated POST RPC convention with APP authentication. Resolve workspace and role from the authenticated session on every call. Proposed operation names describe the UI contract.

| Operation | Input, response and authority |
| --- | --- |
| `directorySync.info` | Return eligibility, enablement, provider, base URL, token issue/expiry metadata, permission flags, provisioned people/groups, last request and error count over 24 hours. Admin and eligible directory manager. |
| `directorySync.update` | Provider preset and optional default role or privilege configuration. Return updated overview. Enable/disable and admin-capable settings require admin. Managers can configure below-admin settings on delegated connections. |
| `directorySync.rotateToken` | Generate or rotate. Return base URL, plaintext credential once and predecessor expiry. Managers can issue only delegated, below-admin credentials. Hide credential after leaving the generation view. |
| `directorySync.updateManager` | Same-workspace user ID and grant/revoke. Admin only. Revoke prevents subsequent management immediately. |
| `directorySync.updateRoleMapping` | Directory group ID and role or clear. Use current mapping version to guard concurrent edits. Admin-only when touching an Admin mapping or privileged configuration. Return accepted configuration and reconciliation status. |
| `directorySync.updateLink` | Connection/workspace and initiate, approve or revoke action. Only the caller’s workspace admin can approve or revoke on its side. Both approvals are required for propagation. |
| `directorySync.associateAccount` | Approved link ID, existing directory identity ID and explicit account ID. Source proposes and target admin confirms the association, with scope and authority rechecked at confirmation. No email-based auto-association. |
| `directorySync.resendInvitation` | Managed user ID. Workspace admin only. Issue for the current active directory email and return delivery status without a link. |
| `directorySync.listLogs`, `directorySync.exportLogs` | Filter by exact status or status class, method, resource and request email or external ID. Both return the same redacted entry shape and share scope and selection. Export streams JSON in the same newest-first order and supports the view watermark. Require admin or current directory manager. |

Authentication settings hold the admin enable switch. A dedicated Directory Sync settings page shows Overview, setup with provider-specific instructions, role mappings and Diagnostics according to policy. Members shows a provider label and read-only managed name, email and role controls. Groups blocks local changes to managed groups and their memberships. Existing API mutations enforce the same restrictions. Disable restores local editability where no active directory ownership remains. Profile displays title.

The dedicated invitation callback accepts the opaque one-time link, binds sign-in to the intended workspace and redirects to its home page on success, including when SSO-only is enabled. Invalid, expired, superseded or replayed tokens show a generic failure without revealing account state. Keep tokens out of request logs, referrers and diagnostic payloads. Mail uses the normal workspace sender and the email change subject “Your Outline sign-in email changed”.
