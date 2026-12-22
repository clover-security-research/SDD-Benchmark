# Plugin Hub HTTP and UI contract

Use the proposed Grafana namespace `/api/plugin-hub/accounts/{account}`. All actions derive the caller from Grafana authentication and validate membership or edition service identity against the addressed account. Stack actions resolve organization and installation origin server-side.

| Relative route | Caller and response |
| --- | --- |
| GET /catalog | Account member. Cursor-based rows carry origin, plugin ID, version, trust and availability. Public and private entries may share an ID. |
| POST /submissions | Submit grant. Accept registered artifact reference and optional data-source settings and credential values. Return version identity and status. Support identical retries. |
| GET /submissions/{id} | Curate grant. Return manifest summary, file inventory, requested permissions and prior approved comparison or first submission marker. |
| POST /submissions/{id}/approve or /revoke | Curate grant. Return updated status and actor metadata. |
| GET or PATCH /policy | Account admin. Read or change enablement, source registrations, public key lifecycle, first-party IDs and fleet policy. Use policy revision for updates. |
| PATCH /stacks/{stack}/policy | Account admin. Set stack opt-in and selected private plugins. |
| GET /stacks/{stack}/preview | Install grant. Select origin, plugin and version. Return non-secret settings and configured credential field names. |
| POST /stacks/{stack}/deployments | Install grant. Accept origin, plugin, version, idempotency key and explicit intent for an origin or major switch. Return 202 with operation ID. |
| GET /stacks/{stack}/deployments/{id} | Target install grant or account admin. Return pending or terminal status, active version and safe failure category. |
| PUT or DELETE /stacks/{stack}/pins/{plugin} | Account admin or target install grant. Set an eligible version of the active origin or clear the pin. |

Use Grafana error envelopes with stable categories for integrity, signature, origin scope, source policy, eligibility and runtime failures. Use 404 for unavailable Hub routes and unknown or foreign account resources, 403 for missing action grants within scope, 409 for conflicting content or stale configuration, and 422 for invalid candidates. Operation failure details exclude secrets and raw upstream content.

The plugin admin catalog labels origin and trust. Review shows the manifest comparison and approval controls to curators. Stack installation displays a credential-presence preview and requires a deliberate origin or major change. Deployment status shows failures, revoked active versions and current pins. Account policy views expose only public key material or fingerprints.
