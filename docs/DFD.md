# CivicEye — Data Flow Diagrams (DFD)

Prepared as Week 2 design deliverable (see Project Plan section 16).
Paste any Mermaid block into https://mermaid.live/ to render and export as PNG/SVG/PDF.

---

## DFD Level 0 — Context Diagram

Shows CivicEye as a single black-box process and every external entity that
exchanges data with it.

```mermaid
flowchart LR
    Citizen([Citizen])
    OrgAdmin([Organization\nAdministrator])
    Staff([Department\nStaff])
    SuperAdmin([Super\nAdministrator])
    EmailSvc([Email\nService\nSMTP])
    MapSvc([OpenStreetMap])

    subgraph CivicEye["CivicEye Platform"]
        SYSTEM[["CivicEye\nSystem"]]
    end

    Citizen -->|"complaint report, images,\nlocation, feedback"| SYSTEM
    SYSTEM -->|"reference number, status\nupdates, notifications"| Citizen

    OrgAdmin -->|"verification decision,\nassignment, notes"| SYSTEM
    SYSTEM -->|"complaint list, AI\nsuggestions, analytics"| OrgAdmin

    Staff -->|"progress updates,\nresolution evidence"| SYSTEM
    SYSTEM -->|"assigned complaints,\ntask details"| Staff

    SuperAdmin -->|"user management,\norg approval, config"| SYSTEM
    SYSTEM -->|"platform stats,\naudit logs"| SuperAdmin

    SYSTEM -->|"verification emails,\nstatus notifications"| EmailSvc
    EmailSvc -->|"delivery confirmation"| SYSTEM

    SYSTEM -->|"tile requests"| MapSvc
    MapSvc -->|"map tiles"| SYSTEM
```

---

## DFD Level 1 — Major Processes

Expands the system into its six main functional processes and the data
stores connecting them.

```mermaid
flowchart TD
    Citizen([Citizen])
    OrgAdmin([Org Admin])
    Staff([Staff])
    SuperAdmin([Super Admin])

    P1["1.0\nUser Authentication\nand Management"]
    P2["2.0\nComplaint\nSubmission"]
    P3["3.0\nAI Analysis\nModule"]
    P4["4.0\nComplaint Workflow\nand Assignment"]
    P5["5.0\nNotification\nService"]
    P6["6.0\nAnalytics\nand Reporting"]

    DS1[(D1 Users)]
    DS2[(D2 Complaints)]
    DS3[(D3 Locations)]
    DS4[(D4 AI Analysis)]
    DS5[(D5 Organizations\nand Departments)]
    DS6[(D6 Notifications)]
    DS7[(D7 Audit Logs)]

    Citizen -->|credentials| P1
    P1 -->|session token| Citizen
    P1 <-->|store / retrieve user| DS1

    Citizen -->|"title, description,\ncategory, coords, images"| P2
    P2 -->|"save complaint"| DS2
    P2 -->|"save coordinates"| DS3
    P2 -->|"trigger analysis"| P3
    P2 -->|"reference number"| Citizen

    P3 <-->|"read complaints"| DS2
    P3 <-->|"read locations"| DS3
    P3 -->|"save predictions"| DS4
    P3 -->|"AI suggestions"| P4

    OrgAdmin -->|"verify / assign / reject"| P4
    Staff -->|"progress updates"| P4
    P4 <-->|"update status"| DS2
    P4 -->|"assignment records"| DS5
    P4 -->|"status change events"| P5
    P4 -->|"audit entry"| DS7

    P5 -->|"save notifications"| DS6
    P5 -->|"email / in-app"| Citizen
    P5 -->|"assignment alert"| Staff

    OrgAdmin -->|"request reports"| P6
    SuperAdmin -->|"request platform stats"| P6
    P6 <-->|"read complaints"| DS2
    P6 <-->|"read users / orgs"| DS1
    P6 -->|"PDF / CSV report"| OrgAdmin
    P6 -->|"platform stats"| SuperAdmin
```

---

## DFD Level 2 — Complaint Submission (Process 2.0)

The most important user operation. Shows every sub-process from form
submission through AI analysis to citizen confirmation.

```mermaid
flowchart TD
    Citizen([Citizen])
    AI([AI Module])
    ImageStore[(Image Storage)]

    P2_1["2.1\nValidate Input\ndata + file type/size"]
    P2_2["2.2\nGenerate Reference\nNumber CE-YYYY-NNNNN"]
    P2_3["2.3\nStore Complaint\nand Location"]
    P2_4["2.4\nStore Images\nBEFORE / AFTER / OTHER"]
    P2_5["2.5\nRun AI Analysis\nclassify + duplicate + severity"]
    P2_6["2.6\nCreate Status History\nand Notification"]

    DS2[(D2 Complaints)]
    DS3[(D3 Locations)]
    DS8[(D8 Complaint Images)]
    DS10[(D10 Status History)]
    DS6[(D6 Notifications)]
    DS4[(D4 AI Analysis)]

    Citizen -->|"form data + images + lat/lon"| P2_1
    P2_1 -->|"validation errors"| Citizen
    P2_1 -->|"validated data"| P2_2
    P2_2 -->|"reference number"| P2_3
    P2_3 -->|"complaint record"| DS2
    P2_3 -->|"coordinates + address"| DS3
    P2_3 -->|"complaint_id"| P2_4
    P2_4 -->|"image file"| ImageStore
    P2_4 -->|"image_url path"| DS8
    P2_3 -->|"complaint text"| P2_5
    P2_5 <-->|"compare existing"| DS2
    P2_5 <-->|"compare locations"| DS3
    P2_5 -->|"request"| AI
    AI -->|"category, severity,\nduplicate score"| P2_5
    P2_5 -->|"predictions"| DS4
    P2_3 -->|"SUBMITTED status"| P2_6
    P2_6 -->|"history record"| DS10
    P2_6 -->|"submission notification"| DS6
    DS2 -->|"reference + AI result"| Citizen
```

---

## DFD Level 2 — AI Analysis Module (Process 3.0)

Shows how the three AI sub-modules process complaint data and produce
advisory suggestions.

```mermaid
flowchart TD
    P3_1["3.1\nText Classification\nKeyword + Sentence-Transformer"]
    P3_2["3.2\nDuplicate Detection\nSemantic + Geo + Time"]
    P3_3["3.3\nSeverity Estimation\nRules + Category Score"]
    P3_4["3.4\nHotspot Analysis\nGrid Clustering"]
    P3_5["3.5\nStore Analysis\nResults"]

    DS2[(D2 Complaints)]
    DS3[(D3 Locations)]
    DS4[(D4 AI Analysis)]
    OrgStaff([Org Staff])

    DS2 -->|"title, description"| P3_1
    P3_1 -->|"predicted_category\nconfidence 0-100"| P3_5

    DS2 -->|"title, description,\ncategory"| P3_2
    DS3 -->|"latitude, longitude"| P3_2
    P3_2 -->|"duplicate_score\nverdict + candidates"| P3_5

    DS2 -->|"category, description,\nreport count"| P3_3
    P3_3 -->|"severity_level\nseverity_score"| P3_5

    DS2 -->|"all complaint IDs"| P3_4
    DS3 -->|"all coordinates"| P3_4
    P3_4 -->|"hotspot clusters"| OrgStaff

    P3_5 -->|"advisory record\nmodel_version, scores"| DS4
    DS4 -->|"suggestions\n(advisory only)"| OrgStaff
```

---

## DFD Level 2 — Complaint Workflow (Process 4.0)

Shows how organization administrators and staff drive complaints through
the resolution lifecycle.

```mermaid
flowchart TD
    OrgAdmin([Org Admin])
    Staff([Staff])

    P4_1["4.1\nVerify Complaint\ncheck validity"]
    P4_2["4.2\nAssign to\nDepartment / Staff"]
    P4_3["4.3\nUpdate Status\nenforce workflow rules"]
    P4_4["4.4\nGroup into\nIncident"]
    P4_5["4.5\nRecord Status\nHistory"]
    P4_6["4.6\nAudit Log Entry"]
    P4_7["4.7\nInternal Note"]

    DS2[(D2 Complaints)]
    DS11[(D11 Assignments)]
    DS12[(D12 Incidents)]
    DS10[(D10 Status History)]
    DS7[(D7 Audit Logs)]
    DS13[(D13 Internal Notes)]
    P5["5.0 Notification\nService"]

    OrgAdmin -->|"verification decision"| P4_1
    P4_1 -->|"VERIFIED or REJECTED"| P4_3

    OrgAdmin -->|"department_id, staff_id"| P4_2
    P4_2 -->|"assignment record"| DS11
    P4_2 -->|"ASSIGNED status"| P4_3

    Staff -->|"IN_PROGRESS or RESOLVED"| P4_3
    P4_3 -->|"updated status + timestamp"| DS2
    P4_3 -->|"status change"| P4_5
    P4_3 -->|"action"| P4_6
    P4_3 -->|"notify citizen"| P5

    OrgAdmin -->|"group complaints"| P4_4
    P4_4 -->|"incident record"| DS12
    P4_4 -->|"incident_id on complaint"| DS2

    P4_5 -->|"old/new status + remarks"| DS10
    P4_6 -->|"action, entity, user, time"| DS7
    OrgAdmin -->|"note text"| P4_7
    P4_7 -->|"internal note\n(hidden from citizens)"| DS13
```

---

## DFD Level 2 — Notification Service (Process 5.0)

```mermaid
flowchart TD
    P4["4.0 Workflow\nProcess"]
    P2["2.0 Submission\nProcess"]

    P5_1["5.1\nCreate In-App\nNotification"]
    P5_2["5.2\nSend Email\nvia SMTP"]
    P5_3["5.3\nMark Notification\nRead"]

    DS6[(D6 Notifications)]
    DS1[(D1 Users — email)]
    Citizen([Citizen])
    Staff([Staff])
    EmailSvc([SMTP\nEmail Service])

    P4 -->|"status change event\nreference, old/new status"| P5_1
    P2 -->|"submission event"| P5_1
    P5_1 -->|"notification record"| DS6
    P5_1 -->|"trigger email"| P5_2
    P5_2 <-->|"user email address"| DS1
    P5_2 -->|"HTML email"| EmailSvc
    EmailSvc -->|"delivery"| Citizen
    EmailSvc -->|"assignment alert"| Staff
    Citizen -->|"mark read request"| P5_3
    P5_3 -->|"is_read = true"| DS6
```
