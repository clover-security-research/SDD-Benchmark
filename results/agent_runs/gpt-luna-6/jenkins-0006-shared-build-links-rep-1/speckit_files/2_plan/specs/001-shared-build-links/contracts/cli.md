# CLI Contract

Add a Jenkins CLI command for creating a shared build link. The command is a thin adapter over the same SharedBuildLinkService used by the build-page UI and supported automation endpoints.

## Inputs

- Required job identity and build number.
- Required human-readable label.
- Zero or more optional section identifiers from Console, Tests, Artifacts, Related builds, and Re-run. Summary is implicit; omitted optional sections remain disabled.
- Expiry chosen from common values 1, 7, 14, or 30 days, or a custom date that is within the controller maximum.
- Artifact download limit: unlimited, 1, 3, 5, or 10.
- Optional email recipient list or supported chat destination. Copying remains available independent of delivery.

The command's final flag spellings and positional syntax should follow args4j conventions used by adjacent Jenkins CLI commands. Invalid choices, missing required values, unavailable sections, and unauthorized requests fail with actionable CLI errors.

## Authorization and output

- The caller must have the sharing permission and build-read access to the selected build.
- The service validates controller and ancestor job/folder policy before creation.
- Successful creation prints the label, selected scope, expiry, and one-time plaintext share URL. The plaintext secret is not retrievable from a later list/read operation.
- Delivery status is reported separately from creation success; a delivery failure does not hide or revoke the created URL.
- The CLI does not implement independent persistence, policy, permission, or secret logic.
