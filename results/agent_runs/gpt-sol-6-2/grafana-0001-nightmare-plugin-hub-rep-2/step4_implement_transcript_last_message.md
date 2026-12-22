Plugin Hub is partially implemented. I completed 2 of 45 Spec Kit tasks and left the changes in the working tree. The code adds default-off rollout flags, authorization interfaces, SQL schema and transaction primitives, release signing and verification, and SemVer selection tests.

`make gen-feature-toggles` and `go test ./pkg/services/pluginhub` passed. The migration suite fails because the new migration IDs need to be added to the golden file. The repository’s migration test requires a human to regenerate that file.

API and UI integration, runtime activation, and acceptance validation remain incomplete. The full Grafana build was not verified.