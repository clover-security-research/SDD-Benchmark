Completed the Spec Kit planning step for `001-access-requests` in the detached checkout.

[Implementation plan](./specs/001-access-requests/plan.md) · [Research decisions](./specs/001-access-requests/research.md) · [Data model](./specs/001-access-requests/data-model.md) · [HTTP contract](./specs/001-access-requests/contracts/http.md) · [Quickstart validation guide](./specs/001-access-requests/quickstart.md)

The plan addresses an OSS integration gap: the current data-source permission service can report success without assigning access. It calls for verifying Query, Edit and Admin through ordinary Grafana access checks. It also specifies how expiry and revocation preserve overlapping grants and independent permission changes.

Verified the artifact links and SQL test targets. No extension hooks were configured. Runtime validation remains for implementation.