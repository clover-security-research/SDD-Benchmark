Implemented the alpha container checkpoint and restore feature and marked all 44 tasks complete. The feature gate targets Kubernetes 1.38 to match this checkout. All changes are uncommitted in the working tree.

`make update`, builds for all five affected components, focused unit tests, seven etcd-backed integration tests, and `git diff --check` passed.

All nine end-to-end cases compiled and registered. Live runtime restoration, the 40-replica benchmark, and two-node migration remain unverified because the required cluster and node runtime fixtures were unavailable. [Verification details](./specs/001-container-checkpoint-restore/quickstart.md)