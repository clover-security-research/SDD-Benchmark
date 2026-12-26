Implemented live coediting across the API, Live server, web editor, and published pages. Changes include durable synchronization, presence, offline replay, embedded references, version restoration, PDF exports, and mobile refresh.

**Validation passed**
- All 56 repository checks
- Web, Space, and Live production builds
- 1,718 Docker API tests and 16 focused API tests
- 87 Live tests, 28 editor tests, and 2 web offline tests
- Translation consistency checks

**62 of 63 tasks are complete.** T063 remains open because access latency and responsiveness missed their release targets, and the ten-writer usability study and complete PDF audience review could not be performed.

Promotion remains blocked and the feature defaults to disabled. Results are recorded in [quickstart.md](specs/001-live-coedit/quickstart.md).

All changes remain in the working tree, uncommitted and unpushed.