# CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Order is producer first.

- [x] T001 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R001 Default content.
- [x] T002 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R002 Declare access contracts for the competency reads of atlassian-agent.
- [x] T003 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R003 An error page is summarised, not passed back as data.
- [x] T004 [US2] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R004 The pack extends only the core ontology.
- [x] T005 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R005 Serve the scion-sdk 0.16 line: move the pin, relock, and bind the test.
- [ ] T006 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R006 Serve the surface through the package aggregator: keep the declaration module as the re-export, keep the served surface byte-identical and bind the differential test.
- [ ] T007 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R007 Serve the closed named output models of the configuration reads: one allowlist model per read, the filter narrows the upstream body, bind the enumeration test.
- [ ] T008 [US1] CONN-ATLASSIAN-AGENT-CONNECTOR-CONTENT-R008 Declare every write tool destructive at import time, align every served annotation with the fleet effect classification and bind the enumeration test.
