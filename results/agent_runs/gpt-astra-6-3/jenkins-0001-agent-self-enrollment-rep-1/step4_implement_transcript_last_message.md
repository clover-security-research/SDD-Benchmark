Implemented Jenkins Agent Pools and self-enrollment in the working tree, including token management, inventory admission, agent lifecycle, management pages, CLI commands, and bootstrap templates.

**Validation**
- Maven build and WAR packaging passed.
- All 10 focused tests passed.
- Checkstyle passed.
- All 300 concurrent service enrollments succeeded in 5.643 seconds.

**42 of 43 tasks are marked complete.** T043 remains open because the 500 ms p95 target was missed, and external deployment and partner validation remain outstanding. Inventory destinations currently require approved literal IPv4 origins.

Results and limitations are recorded in [quickstart.md](specs/001-agent-self-enrollment/quickstart.md).

Changes remain uncommitted and unpushed.