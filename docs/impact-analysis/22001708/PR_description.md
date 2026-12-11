# CR3 : Issue #46 The Warehouse Type dropdown on Create Warehouse is empty even when warehouse types exist; it should list them.

**Student:** Auni Nafisa Binti Osman

**Matric no.:** 22001708

**Branch:** assignment_auninafisa

**Baseline analysed:** commit ec054e3

---

## A1:

CR 3: Issue #46 [https://github.com/sahana/eden/issues/46]: "The Warehouse Type dropdown on Create Warehouse is empty even when warehouse types exist; it should list them." Users opening inv/warehouse/create see no options for the warehouse_type_id field although rows exist in inv_warehouse_type.

Classification: Corrective (ISO/IEC 14764). The system already promises this behaviour (the field exists, with a tooltip " If you don't see the Type in the list, you can add a new one by clicking link 'Create Warehouse Type ", modules/s3db/inv.py:196) but fails to deliver it, so the change repairs a fault in existing behaviour.

## A2:

Using IEEE 1219 / ISO/IEC 14764, impact analysis takes place during the Analysis Phase, after the Change Request (CR) has been identified, classified and prioritised.

The inputs to this phase are the validated CR #46 (classified as corrective maintenance), existing source code, issue description, Git history and unit tests. Since no formal design documents are available, these resources are used to understand the existing system.

The purpose of impact analysis is to determine where the fix should be made and which components and tests will be affected, the estimated effort, feasibility and risks of implementing the change.

The decision supported for CR #46 is whether the change is feasible, how much of the system needs to be modified and retested, and whether the CR should be implemented immediately or deferred.

## A3:

Starting Impact Set (SIS): Components directly identified from the CR as needing changes, before dependency tracing. For CR #46: modules/s3db/inv.py (warehouse type requirements and table) and controllers/inv.py (warehouse() and warehouse_type()).

Candidate Impact Set (CIS): All components potentially affected, including SIS and components identified through dependency tracing. For CR #46: The 10 Level-1 and 4 Level-2 components identified in B3 plus the SIS.

Actual Impact Set (AIS): Components that actually required changes after implementation. For CR #46: Potentially the warehouse model and warehouse controller.

False Positive Impact Set (FPIS): Components included in CIS but that did not actually require changes. For CR #46: Potentially warehouse approval handling and organisation site dependencies.

Discovered Impact Set (DIS): Components affected by the change but missed during the initial impact analysis. For CR #46:Potentially runtime ACL records, record-approval settings and Gluon OptionsWidget.

## A4:

Traceability Analysis: Follows links between different development artefacts, such as requirements, design documents, source code and test cases, to identify what needs to be changed or tested.

Dependency Analysis: Examines relationships within the source code, such as function calls, shared data, inheritance and configuration, to identify which components may be affected by a change.

Approach for CR #46: I will mainly rely on dependency analysis because the legacy Eden system has no requirements-to-design traceability matrix or well-maintained feature documentation. The issue description, source code, Git history and unit tests are the main available resources. Therefore, I will trace code dependencies and use existing unit tests to identify the affected areas.

## B1:

The dropdown is the field warehouse_type_id on the Create Warehouse form. I traced it from the form to the table definition, then confirmed with git grep "warehouse_type" 

![b1-grep-1](b1-grep-1.png)
![b1-grep-2](b1-grep-2.png)

| ID | File / symbol | Source |
|----|---------------|----------------|
| S1 | modules/s3db/inv.py L178-196, field warehouse_type_id (requires = IS_EMPTY_OR(IS_ONE_OF(...))) | Traced from the UI to the field. git grep hits at L178 and L183. |
| S2 | controllers/inv.py L180 warehouse_type() (and warehouse() L29) | URL inv/warehouse_type maps to this function. It is also the target of the "Create Warehouse Type" pop-up link (inv.py L191). |
| S3 | modules/templates/default/tasks.cfg (no inv import line) and a new default/inv_warehouse_type.csv | Tracing why the list is empty: only RLPPTM (tasks.cfg:65) and DIRECT/Sarvodaya (tasks.cfg:26) import warehouse types. |

## B2:

Tool 1 – VS Code Pylance (static). Find All References on warehouse_type_id gave only 2 results in 1 file: the definition and the warehouse_type_id() call in inv.py. 

![b2-find-references](b2-find-references.png)

Call Hierarchy gave only disease_testing_report_resource in disease.py, which has nothing to do with warehouses.

![b2-call-hierarchy](b2-call-hierarchy.png)

Tool 2 – git grep (data dependency). git grep -nE "warehouse_type_id|inv_warehouse_type" shows the field is used in inv.py L241 and L310, the RLPPTM template (L674, L722, L740), the CSV importers (warehouse.xsl L233 and L303, warehouse_type.xsl L45 and L73), tasks.cfg of RLPPTM and DIRECT/Sarvodaya, and the unit tests (L243). 

![b2-grep-type](b2-grep-type.png)

git grep -nw "inv_warehouse" returns 100 hits, but most use the warehouse table, not its type.

![b2-grep-warehouse-1](b2-grep-warehouse-1.png)

![b2-grep-warehouse-2](b2-grep-warehouse-2.png)

Tool 3 – Claude Code in VS Code (AI). Prompt: "In this Sahana Eden repo, the Warehouse Type dropdown on Create Warehouse (inv_warehouse.warehouse_type_id in modules/s3db/inv.py) shows no options. List every file, function, CSV/XSL import, config or template that depends on inv_warehouse_type or warehouse_type_id, with file paths and line numbers, and say whether each is a call, data, configuration or co-change dependency." 

![b2-claude-1](b2-claude-1.png)

![b2-claude-2](b2-claude-2.png)

The listed lines by Claude against my grep output match. Two findings were accepted and marked as AI-suggested in B3: the missing seed data in the default template (S3) and the outdated organisation_id reference in warehouse_type.xsl (C6).

## B3:

| ID | Component | Dependency | Level | Source | Action |
|----|-----------|------------|-------|--------|--------|
| S1 | inv.py warehouse_type_id L178-196 | – (SIS) | 0 | B1 | modify (if cause B) |
| S2 | controllers/inv.py warehouse_type() L180 | – (SIS) | 0 | B1 | modify (if cause B) |
| S3 | default/tasks.cfg + new default/inv_warehouse_type.csv (AI) | configuration | 0 | Claude Code, confirmed by grep | modify/create (if cause A) |
| C1 | inv.py L241 inv_warehouse uses warehouse_type_id() | data | 1 | git grep | retest |
| C2 | inv.py L310 list_fields | data | 1 | git grep | retest |
| C3 | validators.py IS_ONE_OF | call | 1 | inv.py L183, code reading | retest |
| C4 | RLPPTM/customise/inv.py L674, L722, L740 | data | 1 | git grep | retest |
| C5 | static/formats/s3csv/inv/warehouse.xsl L233, L303 | data | 1 | git grep | retest |
| C6 | static/formats/s3csv/inv/warehouse_type.xsl L45-73, stale organisation_id (AI) | data / co-change | 1 | Claude Code, confirmed by reading the file | modify (optional cleanup) |
| C7 | RLPPTM/tasks.cfg:65, DIRECT/Sarvodaya/tasks.cfg:26 + their type CSVs | configuration | 1 | git grep | retest |
| C8 | Menus: core/ui/menus.py:1047, DIRECT/menus.py:300 | configuration | 1 | git grep | retest |
| C9 | unit_tests/s3db/inv.py L243, L3659-3663 | test / data | 1 | git grep | retest |
| C10 | modules/s3cfg.py, default/config.py | co-change | 1 | git history (18b8f760d) | retest |
| D1 | auth.py s3_accessible_query | call | 2 (from C3) | hand trace (B4) | retest |
| D2 | permissions.py accessible_query | call | 2 (from D1) | hand trace (B4) | retest |
| D3 | default/auth_roles.csv inv ACL rows | configuration | 2 (from D2) | reading permission code | modify (only if cause B is an ACL gap) |
| D4 | RLPPTM custom crud_form | data | 2 (from C4) | git grep | retest |

Ripple graph

![b3-ripple-graph](b3-ripple-graph.png)

## B4:

The dependency was manually traced from the warehouse_type_id field in the warehouse model to the permission-handling components to understand why the dropdown might be empty even when warehouse type records exist.

Trace: (S1 → C3 → D1 → D2):

1. S1 – Warehouse type field (modules/s3db/inv.py, L178–188): warehouse_type_id uses IS_ONE_OF(db, "inv_warehouse_type.id", ...) 
The warehouse_type_id field uses IS_ONE_OF(db, "inv_warehouse_type.id", ...) to retrieve warehouse type records from the inv_warehouse_type table. The validator generates the available dropdown options.

![b4-1-inv](b4-1-inv.png)

2. C3 – IS_ONE_OF validator (modules/core/validators.py) – Level 1
The options() method inside IS_ONE_OF builds the query used to retrieve dropdown options. It calls current.auth.s3_accessible_query("read", table) to filter records according to the current user's read permissions.To fill the dropdown, IS_ONE_OF.options() builds its query in validators.py, which calls current.auth.s3_accessible_query("read", table) 

![b4-2-validators](b4-2-validators.png)

3. D1 – Accessibility query (modules/core/auth.py) – Level 2
The s3_accessible_query() function handles the accessibility query and passes it to permission.accessible_query() for permission checking. If the user has no matching ACL it returns "no records", so the dropdown is empty even when types exist (cause B).

![b4-3-auth](b4-3-auth.png)

4. D2 – Permission handling (modules/core/permissions.py) – Level 3

The accessible_query() function applies permission rules to determine which records the current user can access. If the user cannot read any warehouse type records, the query may return no matching records. Consequently, the dropdown may appear empty even though warehouse type records exist in the database.

Likely false positives: 
(1) disease.py from the Call Hierarchy: a name match only. 
(2) req.py and controllers/req.py from co-change: they change with inv.py because inventory and requests are coupled, not because of warehouse types. 
(3) The dormant commented-out code in inv.py (L148, L186, L200, L205-209). 
(4) Most of the 100 inv_warehouse hits: they use the warehouse table or its site_id, not the type.

Possible missing item (DIS): 
(1) The user's permission rows and the record-approval setting live in the database/config, not in the code, so no tool could show them. 
(2) On an already-created database, adding the seed CSV (S3) changes nothing until the types are imported (inv/warehouse_type/import) or the database is prepopulated again. 

## B5:

Size: modify 1-3 components, depending on the cause (A: S3 only. B: S1 and/or S2, plus D3 if it is an ACL gap), plus the optional cleanup C6. Retest about 12 components: C1-C5, C7-C10, D1, D2, D4.

Risk: Medium. The edit is small, but not yet confirm which cause applies, and the two causes live in different places (seed data and permissions). A wrong fix for cause B could show types to users who should not see them. It would be High only if the fault were inside the shared IS_ONE_OF or the permission engine, which many other fields use.

| Tool | Strength | Limitation |
|------|----------|------------|
| VS Code Pylance (References / Call Hierarchy) | Quick and exact for direct Python calls in the editor | Found only 2 references and one unrelated caller; cannot follow Eden's dynamic table loading, CSV/XSL or config files |
| git grep | Finds every use, including XSL, CSV and tasks.cfg | Text only: 100 hits for inv_warehouse, mostly irrelevant; misses names built at runtime |
| Claude Code (AI) | Fast, wide list that surfaced the seed-data cause I had not considered | Can be wrong or over-confident (it claimed the validator works without reading it), so every item had to be checked |