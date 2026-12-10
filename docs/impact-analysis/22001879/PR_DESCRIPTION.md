# CR #7: Prevent Disabled Users from Re-Enabling Accounts via Guessable Email-Verification Keys (Issue #14)

| Field | Value |
| :--- | :--- |
| **Repository / Fork** | [`sahana/eden`](https://github.com/sahana/eden) (fork: `kimimhdzr/eden`) |
| **Branch** | `assignment_22001879` |
| **Matric No.** | `22001879` |
| **Issue Tracker Link** | https://github.com/sahana/eden/issues/14 |
| **Pre-Change Baseline Analysed** | `1b8433842~1` (`4efe6b235`) |
| **Ground-Truth Fix Commit (B4 only)** | `1b8433842` (*"Modify email verification process to prevent key guessing"*) |

> **Methodological Note:** Issue #14 is a closed issue already merged on `master` in commit `1b8433842`. To keep the analysis strictly pre-change, all code inspection, static analysis, data-dependency tracing, and version-history queries in Parts A and B1–B3 were executed against the pre-fix parent commit `1b8433842~1` (`4efe6b235`). Commit `1b8433842` was excluded from estimation and is referenced only in **B4** as the ground-truth Actual Impact Set (AIS) to validate estimate accuracy.

<!-- All referenced screenshots and graphs are committed under docs/impact-analysis/22001879/ on branch assignment_22001879. -->

---

## Part A: Impact Analysis in the Maintenance Process

### A1. Describe and classify the CR

**Change Request Summary ([Issue #14](https://github.com/sahana/eden/issues/14)):**
On pre-fix Sahana Eden (`1b8433842~1`), the email-verification endpoint matches the URL path argument directly against `auth_user.registration_key`. Because disabled accounts store the literal status sentinel `"disabled"` in that same column, a disabled user or attacker can visit `/default/user/verify_email/disabled` to clear the sentinel, re-enable the account, and log straight in.

CR #7 replaces this raw one-click key lookup with a two-part confirmation flow. The fix hashes the URL key together with a separate emailed activation code using `keyhash(key, code)`, ensuring that plaintext status sentinels stored in `registration_key` can never match a verification request.

**Classification (ISO/IEC 14764):** **Corrective maintenance**

**Justification:**
This change fixes a live, exploitable authentication and authorization defect in deployed software. Disabled accounts violate the core security requirement that disabled users must not be able to authenticate or self-reactivate.

* **Not adaptive:** No external OS, framework, or regulatory environment changed.
* **Not perfective:** The fix corrects broken access-control behaviour rather than adding a requested UX or performance enhancement.
* **Not preventive:** The vulnerability is an active, reproducible exploit rather than a latent structural flaw in currently working code.

---

### A2. Position impact analysis in the maintenance process

In **ISO/IEC 14764**, impact analysis belongs to the **Problem and Modification Analysis** process, specifically within the **Analysis** activity. That position corresponds directly to **Phase 2: Analysis** in **IEEE 1219**. It runs immediately after *Problem/Modification Identification, Classification, and Prioritization* and strictly before *Design* and *Modification Implementation*.

* **Inputs received for CR #7:**
  * **Modification Request:** The classified and prioritized request for [Issue #14](https://github.com/sahana/eden/issues/14), a high-priority corrective security defect affecting account disabling and email verification.
  * **Pre-fix system baseline:** The repository state at `1b8433842~1` (`4efe6b235`). This includes the core authentication subsystem, the default user controller, the `auth_user` table definition, deployment configuration, and version-control history.
  * **Operational constraints:** Valid new-user email verification, administrator disable/enable workflows, and existing deployment templates (`default`, `RLP`, `RLPPTM`, `BETRA`, `GIMS`, `MRCMS`) must keep working without breaking existing accounts or forcing downtime-inducing schema migrations.

* **Decisions supported for CR #7:**
  * **Technical feasibility without schema migration:** Analysis confirms that `auth_user.registration_key` already has `length=512`. Storing a SHA-512 hash therefore requires no database DDL migration.
  * **Modification vs. regression scope:** Analysis separates the 4 components across 3 files that require direct edits (core authentication logic, the user controller, and the confirmation form view) from the 14 downstream or coupled components that only require regression testing.
  * **Effort, risk, and release approval:** Estimating developer effort at ~1–2 days and rollout risk at `Medium` gives maintainers concrete inputs for a go/no-go decision before entering *Design* and *Modification Implementation*. In particular, the risk assessment flags that replacing one-click verification links invalidates pending verification emails still sitting in user inboxes.

---

### A3. Define the impact sets

Under the lecture impact-set definitions, the **Candidate Impact Set (CIS)** is the entire estimated impact set and already includes the Starting Impact Set ($\text{SIS} \subseteq \text{CIS}$). Using $\text{CIS}$ directly as the pre-change estimate gives consistent set definitions for false positives ($\text{FPIS} = \text{CIS} - \text{AIS}$) and discovered impacts ($\text{DIS} = \text{AIS} - \text{CIS}$).

* **Starting Impact Set (SIS):** Initial components identified directly from the change request as requiring direct change, or serving as the direct data anchor; forms the starting subset of the CIS ($\text{SIS} \subseteq \text{CIS}$).
  * *For CR #7:* 4 starting items — 3 authentication and routing code components plus the `auth_user.registration_key` database column as the shared data anchor; see **B1** for exact locations.

* **Candidate Impact Set (CIS):** The complete estimated impact set assembled before editing code — combining the starting set (SIS) with all downstream and coupled candidates found by dependency analysis.
  * *For CR #7:* 19 total estimated items — the 4 starting items at Level 0 plus 15 ripple-level candidates across Ripple Levels 1–3 spanning authentication helpers, account controls, settings, views, admin user management, and deployment templates; see **B1** and **B3** for the full tables and ripple graph.

* **Actual Impact Set (AIS):** The real set of components actually modified, or genuinely impacted, once implementation and verification finish.
  * *For CR #7:* The 3 code and view files modified in fix commit `1b8433842` across core authentication, user-controller routing, and an email-verification view, plus a routine `VERSION` metadata bump; see **B4**.

* **False Positive Impact Set ($\text{FPIS} = \text{CIS} - \text{AIS}$):** Components included in the CIS estimate that turn out unaffected and require no modification.
  * *For CR #7:* Includes the 3 likely false-positive candidates — password reset, account unlock, and template-specific verification overrides — along with the remaining untouched retest-only candidates; see **B4**.

* **Discovered Impact Set ($\text{DIS} = \text{AIS} - \text{CIS}$):** Components genuinely impacted during implementation or testing that were missed by initial dependency tracing.
  * *For CR #7:* In commit `1b8433842`, the **Actual DIS** is **`0` missed Python/code files** because all 3 modified code and view files were inside the CIS, leaving only routine `VERSION` outside the CIS. However, **4 potential / dynamic DIS risks** remain invisible to static analysis: runtime resource-customisation hooks, dynamic template view overrides, internationalisation catalogs, and missing unit tests; see **B4**.

---

### A4. Traceability versus dependency analysis

**Traceability analysis** follows explicit, documented links maintained across the software lifecycle. It maps requirements such as SRS items or user stories to architecture specifications, source modules, and test cases. **Dependency analysis**, by contrast, inspects technical relationships directly inside the repository. It extracts call graphs, class inheritance, shared database columns, configuration bindings, and historical version-control co-changes without relying on external documentation.

**Method chosen for CR #7:** **Dependency analysis.**

**Justification from the Sahana Eden repository:**
Sahana Eden is a ~15-year-old legacy web2py codebase with no maintained requirements-to-code traceability matrix. Three concrete repository gaps rule out traceability analysis for this change:

1. **No design specs for internal auth contracts:** The Sphinx documentation under `docs/` covers high-level deployment and developer guidance only. It does not document the internal sentinel conventions stored in `auth_user.registration_key` (`""`, `None`, `"disabled"`, `"pending"`, `"blocked"`, `"rejected"`).
2. **Sparse test traceability:** Only ~8 of ~40 domain modules have unit tests. The core authentication unit-test suite contains 7 test classes (`AuthUtilsTests`, `SetRolesTests`, `RoleAssignmentTests`, `RecordOwnershipTests`, `RecordApprovalTests`, `RealmEntityTests`, `LinkToPersonTests`), yet **0 tests** cover `register()` or `verify_email()`.
3. **Organic historical evolution:** Running `git blame` on `AuthS3.verify_email()` shows that the method was patched piecemeal from 2012 through 2021 without linked specification artifacts.

Because upstream requirements and test links do not exist for this flow, source-level static analysis, data-dependency tracing, and git co-change mining provide the only reliable way to bound the blast radius.

---

## Part B: Performing the Impact Analysis

### B1. Identify the SIS

Four direct starting items are introduced below as `SIS-1`–`SIS-4` on the pre-fix baseline `1b8433842~1` (`4efe6b235`). They consist of 3 code components across 2 files plus 1 database column serving as the shared data anchor:

| ID | Component (File Path & Symbol) | Pre-Fix Lines (`1b8433842~1`) | Expected Direct Change | How Found |
| :--- | :--- | :--- | :--- | :--- |
| **SIS-1** | `modules/core/aaa/auth.py` :: `AuthS3.verify_email()` *(+ new `keyhash()` helper)* | `L1721–1756` | Pre-fix code performs a direct `GET` lookup matching `utable.registration_key == request.args[-1]`. The fix replaces this with an activation-code `POST` confirmation form that checks `utable.registration_key == self.keyhash(key, code)` and cleanly rejects missing or unmatched keys. | Read [Issue #14](https://github.com/sahana/eden/issues/14) and traced `/default/user/verify_email/<key>` from `controllers/default.py:L1121` (`auth()`) to `AuthS3.verify_email()`. Confirmed the definition with `git grep -n "def verify_email"`. |
| **SIS-2** | `modules/core/aaa/auth.py` :: `AuthS3.register()` & `AuthS3.__init__()` (`messages.verify_email`) | `L195`, `L1573`, `L1601–1618` | Pre-fix `register()` stores raw `str(uuid4())` as `utable.registration_key.default` (`L1573`) and emails only the verification link. The fix generates both a URL `key` (`uuid4`) and an activation `code`, stores `self.keyhash(key, code)` instead, and includes `%(code)s` in `messages.verify_email` (`L195`, `L1608–1610`). | Ran `git grep -n "registration_key"` and `git grep -n "verify_email"`. These searches located default key generation and verification email formatting. |
| **SIS-3** | `controllers/default.py` :: `user()` | `L1017–1025`, `L1118–1121` | Pre-fix `user()` runs an unguarded raw-key pre-lookup (`utable.registration_key == key` at `L1017–1025`) and falls through to `else: form = auth()` (`L1121`). Because a hashed key cannot match before the activation code is submitted, the fix removes that pre-lookup and adds an explicit `elif arg == "verify_email":` branch calling `auth.verify_email()` with a page title. | Traced the web2py HTTP route `/eden/default/user/verify_email/<key>` directly to the `default` controller's `user()` action. |
| **SIS-4** *(Data Anchor)* | `DB: auth_user.registration_key` (`modules/core/aaa/auth.py` :: `AuthS3.define_tables()`) | `L310–312` (`length=512`) | **Stored value format only (no schema/DDL migration):** Pre-fix unverified rows store a 36-char UUID string. The fix stores a SHA-512 `CRYPT` hash (~135 chars), which fits inside the existing `length=512` column while leaving sentinel values (`"disabled"`, `"pending"`, `"blocked"`, `""`, `None`) untouched. | Searched `Field("registration_key"` in `modules/core/aaa/auth.py`. Verified column length, nullability, and defaults before designing the token format. |

---

### B2. Dependency analysis with tools

Three deterministic repository analysis tools were run against pre-fix commit `1b8433842~1` (`4efe6b235`) to trace outward from `SIS-1`–`SIS-4`, alongside a **declared AI coding assistant** used as a supplementary aid:

1. A **Python `ast` static analyzer** (`docs/impact-analysis/22001879/run_ast_analysis.py`) extracting class inheritance, module imports, and multi-hop call graphs.
2. **`git grep` static data-dependency tracing** locating all reads and writes of `registration_key` and `verify_email`.
3. **`git log` and `git blame` version-history analysis** measuring co-change coupling and code provenance.
4. A **declared AI coding assistant** used to author the AST script, format the verified terminal outputs and ripple graph, and suggest indirect template and dynamic web2py dependencies for manual code verification.

#### Tool 1 (Static Analysis Tool): Python `ast` Call-Graph, Inheritance & Import Analyzer

**Command run on `1b8433842~1`:**
```bash
python3 docs/impact-analysis/22001879/run_ast_analysis.py
```

![Tool 1: Python AST Static Analyzer output on pre-fix commit 1b8433842~1](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b2_tool1_static_ast_callgraph.png)

> **Visual & Reproducibility Note:** The three B2 terminal visuals (`b2_tool1`–`b2_tool3`) and the B3 diagram (`b3_cis_ripple_graph.png`) were programmatically formatted from the real command outputs collected on `1b8433842~1` (not raw desktop screenshots). Running `python3 docs/impact-analysis/22001879/run_ast_analysis.py` from the repository root reproduces Tool 1's output directly.

**What the output shows:**
1. **Inheritance and module imports (`modules/core/aaa/auth.py`):** Pre-fix `class AuthS3(AccountLockingMixin, Auth)` spans `L58–5628` and defines 76 methods. The AST analyzer proves it inherits from web2py's `gluon.tools.Auth` (`L43`) and imports three sibling AAA modules across `L53–55`: `.lock.AccountLockingMixin` (`L53`), `.permissions.S3Permission` (`L54`), and `.consent.ConsentTracking` (`L55`).
2. **Multi-hop static call graph from `AuthS3.verify_email()` (`L1721–1756`):**
   * **Level 1 (`verify_email` direct `self.*` calls):** `verify_email()` calls `self.s3_verify_user()` (`L1746` → `AuthS3:L2624`), `self.login_user()` (`L1751` → `AuthS3:L1154`), and inherited `self.log_event()` (`L1754` → `gluon.tools.Auth`).
   * **Level 2 (`s3_verify_user` and `login_user` calls):** `s3_verify_user()` invokes `s3_approver()` (`L2649`), `s3_link_user()` (`L2672`), `s3_approve_user()` (`L2673`), and `s3_approve_user_message()` (`L2713`). In parallel, `login_user()` invokes `s3_set_roles()` (`L1177`), `set_cookie()` (`L1180`), `AccountLockingMixin.unlock_user()` (`L1183` → `lock.py:L122`), and `s3_logged_in_person()` (`L1226`).
   * **Level 3 (downstream approval and unlock calls):** `s3_approve_user()` invokes `get_system_roles()` (`L2786`), `s3_link_user()` (`L2843`), `s3_auth_user_register_onaccept()` (`L2850`), and `s3_send_welcome_email()` (`L2876`). In addition, `s3_link_user()` calls its link helpers (`L2899–2920`), and `lock.py::unlock_user:L146` calls `send_user_unlocked_email()`.
3. **Shared calls from `AuthS3.register()` (`L1357–1648`):** Pre-fix `register()` shares direct Level-1 calls to `s3_verify_user()` (`L1622`), `login_user()` (`L1597`, `L1630`), `set_cookie()` (`L1633`), `log_event()` (`L1636`), and `s3_send_welcome_email()` (`L1599`). It also contains a static call to `s3_approve_user()` at `L1585`, which runs only on the first-user auto-approve path.
4. **Web2py dynamic-dispatch blind spot in `controllers/default.py :: user()` (`L1010–1159`):** Across all 17 imports in `controllers/default.py`, **0** import `AuthS3` or `core.aaa.auth`, and the AST check reports `'auth'` bound locally/imported = `False`. At `L1119–1121`, `form = auth()` invokes a web2py execution-environment global (`gluon.tools.Auth.__call__`), proving that purely static import and call graphs miss the `controllers/default.py:L1121 -> AuthS3.verify_email()` dispatch edge.

---

#### Tool 2 (Static Data-Dependency Analysis): `git grep` Column & Symbol Read/Write Trace

**Commands run on `1b8433842~1`:**
```bash
git grep -c "verify_email" 1b8433842~1
git grep -n "verify_email" 1b8433842~1 | grep -E "arg ==|verify_email_next|user/verify_email|def verify_email|class verify_email"
git grep -c "registration_key" 1b8433842~1 | sort -t: -k3 -nr | head -n 10
git grep --heading -n "registration_key" 1b8433842~1 -- modules/core/aaa/auth.py controllers/default.py \
  modules/core/methods/account.py controllers/admin.py modules/templates/RLP*/controllers.py
```

![Tool 2: Static Data-Dependency Analysis via git grep on pre-fix commit 1b8433842~1](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b2_tool2_data_dependency_grep.png)

**What the output shows:**
1. **`verify_email` symbol footprint — 38 total matches across 5 files:** Matches appear in `controllers/default.py` (4), `models/00_settings.py` (1), `modules/core/aaa/auth.py` (11), `modules/templates/RLP/controllers.py` (11), and `modules/templates/RLPPTM/controllers.py` (11). This trace immediately exposes the configuration link at `models/00_settings.py:L191` (`auth_settings.verify_email_next = URL(c="default", f="index")`) and two template-specific `verify_email(CustomController)` overrides at `RLP:L1144` and `RLPPTM:L1554`.
2. **`registration_key` data-dependency footprint — 97 total matches across 24 files:** Inspection of the 6 primary files surfaces **12 active WRITEs** and **32 active READs** touching this shared column:
   * **Root-cause writer (`modules/core/methods/account.py`):** Pre-fix `disable_user()` writes `db(table.id == user_id).update(registration_key = "disabled")` at `L92`. Conversely, `enable_user()` checks `!= "disabled"` at `L110` and clears the column to `None` at `L114`.
   * **Core auth readers and writers (`modules/core/aaa/auth.py`):** Readers and writers span `login_bare()` and `login()` (`L535`, `L744`, `L747`, `L750`), `reset_password()` and `request_reset_password()` (`L1022`, `L1054`, `L1135`), `register()` (`L1573`), `verify_email()` (`L1736`), and `s3_set_roles()` (`L3994`). Downstream state transitions write `"pending"` in `s3_verify_user()` (`L2653`, read at `L2655`) and clear the column to `""` in `s3_approve_user()` (`L2857`).
   * **Admin and maintenance consumers:** `controllers/admin.py` contains **16 matches** (`L148`, `L192`, `L270`, `L302`) filtering `"disabled"` accounts and active keys. Five template purge scripts (`modules/templates/{BETRA,GIMS,MRCMS,RLP,RLPPTM}/maintenance.py`) select unverified accounts via `~(utable.registration_key.belongs("", "disabled", "blocked", "pending"))`, an invariant that remains valid for hashed keys.
   * **In-repo reference pattern discovered:** Both `RLP/controllers.py` (`L390`, `L1206`) and `RLPPTM/controllers.py` (`L1002`, `L1616`, `L2131`) **already implement `keyhash(key, code)`** independently. This proves the target fix pattern is established in Eden and confirms that neither template breaks when `AuthS3` changes.

---

#### Tool 3 (Version History Analysis): `git log` Co-Change Frequency & `git blame` Provenance

**Commands run on `1b8433842~1`:**
```bash
git log --format="%H" 1b8433842~1 -- modules/core/aaa/auth.py | xargs -I{} git diff-tree --no-commit-id --name-only -r {} | grep -Ev '^(VERSION|languages/)' | sort | uniq -c | sort -rn
git log -n 25 --format="%H" 1b8433842~1 -- controllers/default.py | xargs -I{} git diff-tree --no-commit-id --name-only -r {} | grep -Ev '^(VERSION|languages/)' | sort | uniq -c | sort -rn
git blame --date=short -L 1016,1025 1b8433842~1 -- controllers/default.py
git blame --date=short --abbrev=6 -L 1721,1756 1b8433842~1 -- modules/core/aaa/auth.py
```

![Tool 3: Git Co-Change and Provenance Analysis on pre-fix commit 1b8433842~1](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b2_tool3_git_history_cochange.png)

**What the output shows:**
1. **`modules/core/aaa/auth.py` co-change profile (38 commits, `2021-11-11` .. pre-CR #7):** Filtering out routine noise from `VERSION` (30 commits) and `languages/de.py` (4 commits) reveals clear architectural coupling:
   * **Strongest co-change partners:** `modules/s3cfg.py` (**13 / 34.2%**), `modules/s3db/org.py` (**8 / 21.1%**), `modules/s3db/pr.py` (**8 / 21.1%**), and `controllers/admin.py` (**6 / 15.8%**).
   * **CR #7-relevant co-changes:** `controllers/default.py` (**3 / 7.9%**), `models/00_settings.py` (**2 / 5.3%**), `modules/templates/RLPPTM/controllers.py` (**2 / 5.3%**), `modules/core/aaa/lock.py` (**1 / 2.6%**), and `modules/core/methods/account.py` (**1 / 2.6%**).
2. **`controllers/default.py` co-change profile (last 25 commits, `2021-07-23` .. pre-CR #7):** Excluding `VERSION` (21 commits) and `languages/de.py` (3 commits), the top coupled partners are `modules/s3cfg.py` (**12 / 48.0%**), `controllers/admin.py` (**9 / 36.0%**), `models/00_settings.py` (**5 / 20.0%**), `modules/templates/RLPPTM/controllers.py` (**5 / 20.0%**), and `modules/core/aaa/auth.py` (**3 / 12.0%**). Counting 3 earlier commits under its pre-Nov-2021 path `modules/s3/s3aaa.py`, plus `views/*` templates co-changing in **8 / 25** commits, corroborates hidden coupling across `default.py`, settings, admin user management, and views.
3. **`git blame` provenance:**
   * **`controllers/default.py:L1016–1025`:** This block was last modified on **2020-01-27** by Fran Boon in commit `187f7853d8` solely to restore `session.s3.language` before verification. That edit duplicated the raw `registration_key == key` query outside `AuthS3`.
   * **`modules/core/aaa/auth.py:L1734–1756`:** The core `AuthS3.verify_email()` lookup and approval sequence dates back to **2012–2016** across commits `8933169`, `3ca29fd`, `054b723`, `da702b2`, `99740b7`, and `3377ce8` under `s3/s3aaa.py`; commit `70ce24c` on `2021-11-11` only moved and reformatted it. That ~9.5-year hiatus since its last logic edit — and >13 years since its 2012 query — explains why legacy one-click raw-key verification remained in core Eden even after newer templates (`RLP`, `RLPPTM`) adopted hashed activation codes.

---

#### Tool 4 (AI Coding Assistant — Declared Supplementary Tool, Code-Verified)

1. **Scope of AI assistance:** Used alongside Tools 1–3 to (a) author the reproducible Python `ast` script (`docs/impact-analysis/22001879/run_ast_analysis.py`), (b) programmatically format the verified `1b8433842~1` tool outputs (`b2_tool1`–`b2_tool3`) and render `b3_cis_ripple_graph.png`, and (c) suggest indirect template and dynamic web2py dependencies to check.
2. **Prompt used:**
   > *"Analyse CR #7 (sahana/eden Issue #14) against pre-fix commit `1b8433842~1` in this repository. Trace the SIS in `modules/core/aaa/auth.py` and `controllers/default.py`, run Python AST call-graph analysis, `git grep` on `registration_key` and `verify_email`, and `git log`/`git blame` co-change history, then help organize the CIS across ripple levels and identify potential FPIS and DIS items."*
3. **Verification against the code:** Every AI-suggested file path, line number, match count, and code excerpt was manually verified against pre-fix commit `1b8433842~1` (`4efe6b235`) and ground-truth commit `1b8433842` (referenced in **B4** only). All AI-suggested items are explicitly marked **`[AI-suggested, verified]`** in the **B3** CIS table and **`[AI-suggested, verified against 1b8433842~1]`** in **B4** (the 4 potential / dynamic DIS risks).

---

### B3. Build the CIS with ripple levels

Under the lecture definition ($\text{SIS} \subseteq \text{CIS}$), the complete **CIS contains 19 estimated components**: the **4 starting items (`SIS-1`–`SIS-4`, Level 0 from B1)** plus the **15 ripple-level candidates (`C1`–`C15`, Ripple Levels 1–3)** surfaced via Tools 1–4 and tabulated below (**8** at Level 1, **6** at Level 2, and **1** at Level 3; totaling **1 `modify`** and **14 `retest only`**):

| Component | Dependency Type | Ripple Level | How Found | Action |
| :--- | :--- | :---: | :--- | :--- |
| **C1:** `modules/core/aaa/auth.py` :: `AuthS3.s3_verify_user()` (`L2624–2757`, writes `"pending"` at `L2653`) | `call`, `data` | 1 | Tool 1 AST call graph (`verify_email:L1746`, `register:L1622`) & Tool 2 `git grep registration_key` (`L2653`, `L2655`) | retest only |
| **C2:** `modules/core/aaa/auth.py` :: `AuthS3.login_user()` (`L1154–1240`, session login) | `call` | 1 | Tool 1 AST call graph (`verify_email:L1751`, `register:L1597, L1630`) | retest only |
| **C3:** `gluon.tools.Auth` :: `__call__()` & `log_event()` (inherited base-class dispatch/log) | `inheritance`, `call` | 1 | Tool 1 AST inheritance (`auth.py:L43, L58`) & calls (`L1754`, `L1636`); runtime `auth()` at `default.py:L1121` | retest only |
| **C4:** `modules/core/methods/account.py` :: `ManageUserAccount.disable_user()` & `enable_user()` (`L68–120`, writes `"disabled"` at `L92`) | `data`, `co-change` | 1 | Tool 2 `git grep registration_key` (`L92`, `L110`, `L114`) & Tool 3 `git log` co-change (1/38 with `auth.py`) | retest only |
| **C5:** `modules/core/aaa/auth.py` :: `AuthS3.login()` & `login_bare()` (`L515–543`, `L561–894`, reads `registration_key`) | `data` | 1 | Tool 2 `git grep registration_key` (`L535`, `L744`, `L747`, `L750`) | retest only |
| **C6:** `modules/core/aaa/auth.py` :: `AuthS3.reset_password()` & `request_reset_password()` (`L978–1151`, guards `"disabled"`) *(FPIS?)* | `data` | 1 | Tool 2 `git grep registration_key` (`L1022`, `L1054`, `L1135`) | retest only |
| **C7:** `models/00_settings.py` (`L174`, `L191`) & `modules/s3cfg.py` (`L731–732`) — `verify_email_next`, `registration_requires_verification` | `configuration`, `co-change` | 1 | Tool 2 `git grep verify_email` (`00_settings.py:L191`). Tool 3 co-change: `s3cfg.py` 13/38 (34.2%) & 12/25 (48.0%); `00_settings.py` 2/38 & 5/25 | retest only |
| **C8:** `views/default/user.html` & `views/auth/verify_email.html` — form view rendered by `controllers/default.py:L1128` | `configuration`, `co-change` | 1 | Tool 1 AST inspection of `default.py::user()`, Tool 3 `views/*` co-change (8/25 commits with `default.py`), & manual view inspection (`L1128`) | **modify** |
| **C9:** `modules/core/aaa/auth.py` :: `AuthS3.s3_approve_user()` (`L2760–2876`, clears `registration_key=""` at `L2857`) | `call`, `data` | 2 | Tool 1 AST call graph (`C1` `s3_verify_user:L2673 -> s3_approve_user`) & Tool 2 `git grep registration_key` (`L2857`) | retest only |
| **C10:** `modules/core/aaa/auth.py` :: `s3_approver()`, `s3_link_user()`, `s3_approve_user_message()` (`L3569`, `L2879`, `L2582`) | `call` | 2 | Tool 1 AST call graph (`C1` `s3_verify_user:L2649, L2672, L2713`) | retest only |
| **C11:** `modules/core/aaa/auth.py` :: `s3_set_roles()` (`L3966`) & `modules/core/aaa/lock.py` :: `AccountLockingMixin.unlock_user()` (`L122`) *(FPIS?)* | `call`, `inheritance` | 2 | Tool 1 AST call graph (`C2` `login_user:L1177, L1183`) & Mixin (`L53`, `L58`), Tool 2 (`auth.py:L3994`), & Tool 3 (`lock.py` 1/38 with `auth.py`) | retest only |
| **C12:** `controllers/admin.py` :: `user()` (`L148–304`, 16 `registration_key` queries) | `data`, `co-change` | 2 | Tool 2 `git grep registration_key` (16 matches, `L148–302`). Tool 3 co-change: 6/38 (15.8%) with `auth.py`; 9/25 (36.0%) with `default.py` | retest only |
| **C13:** `modules/templates/default/config.py` (`L40`) & `modules/templates/{BETRA,GIMS,MRCMS,RLP,RLPPTM}/maintenance.py` (unverified purge queries) | `configuration`, `data` | 2 | Tool 2 `git grep registration_key` across 5 template `maintenance.py` purge filters & config inspection (`default/config.py:L40`); **`[AI-suggested, verified]`** | retest only |
| **C14:** `modules/templates/RLP/controllers.py` :: `verify_email` (`L1144`) & `modules/templates/RLPPTM/controllers.py` :: `verify_email` (`L1554`) *(FPIS?)* | `configuration`, `co-change` | 2 | Tool 2: 11 `verify_email` matches each; `registration_key` 4 & 14. Tool 3: `RLPPTM/controllers.py` 2/38 (5.3%) & 5/25 (20.0%); **`[AI-suggested, verified]`** | retest only |
| **C15:** `modules/core/aaa/auth.py` :: `s3_send_welcome_email()` (`L3634`) & `s3_auth_user_register_onaccept()` (`L2482`) | `call` | 3 | Tool 1 AST call graph (`C9` `s3_approve_user:L2876, L2850`) | retest only |

> **Level-2 classification note for `C9` (`AuthS3.s3_approve_user()`):** Along the CR #7 email-verification path, `s3_approve_user()` sits strictly at **Ripple Level 2** via `verify_email:L1746 -> s3_verify_user:L2673 -> s3_approve_user`. Tool 1 also reports a static call from `register:L1585`, but that branch executes only when the very first admin user registers (`len(users) == 1`) and bypasses email verification altogether.

![B3 Ripple-Effect Call and Dependency Graph for CR #7](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b3_cis_ripple_graph.png)

*Figure B3: Ripple-effect dependency graph of the 19-component CIS across four swimlanes — **SIS (Level 0, 4 starting items)**, **Ripple Level 1** (8 ripple candidates: 1 `MODIFY`, 7 `RETEST`), **Ripple Level 2** (6 ripple candidates: all `RETEST`), and **Ripple Level 3 + Possible DIS** (1 ripple candidate + 4 unresolved dynamic/hidden items). Edge colors distinguish dependency types: blue for call, dashed green for data, dashed purple for inheritance or mixin, and dash-dot brown for config, view, or co-change. The **bold red path** traces the exploit chain walked by hand in B4 (`SIS-3 -> SIS-1 -> C1 -> C9 -> C15`), and orange `FPIS?` badges mark the three candidate components evaluated as likely false positives in B4.*

---

### B4. Check your estimate

#### 1. Manual Code Walkthrough (SIS → Level 1 → Level 2 → Level 3)

Tracing the concrete exploit request `GET /eden/default/user/verify_email/disabled` by hand on pre-fix commit `1b8433842~1` confirms why the defect exists and proves the Level-2 and Level-3 ripple chain:

1. **Precondition (`C4` — `modules/core/methods/account.py:L92`):** An administrator disables a user account. Pre-fix `disable_user()` writes the literal string `"disabled"` into the same `registration_key` column used for email-verification keys:
   ```python
   # modules/core/methods/account.py:L92
   db(table.id == user_id).update(registration_key = "disabled")
   ```
2. **Entry Point (`SIS-3` — `controllers/default.py:L1017–1025`, `L1118–1121`):** The attacker requests `/eden/default/user/verify_email/disabled`. `user()` extracts `key = "disabled"`, matches the disabled user in the unguarded pre-lookup at `L1020`, sets `session.s3.language`, and falls through to `auth()` at `L1121`. That call dispatches dynamically through inherited `gluon.tools.Auth.__call__()` (`C3`) into `AuthS3.verify_email()`:
   ```python
   # controllers/default.py:L1017-1025 & L1118-1121
   if arg == "verify_email":
       key = request.args[-1]                     # "disabled"
       query = (utable.registration_key == key)   # matches disabled auth_user!
       user = db(query).select(utable.language, limitby=(0, 1)).first()
       ...
   else:
       # logout or verify_email
       title = ""
       form = auth()
   ```
3. **Vulnerable Verification (`SIS-1` — `modules/core/aaa/auth.py:L1734–1751`):** `AuthS3.verify_email()` repeats the raw equality check `utable.registration_key == key` with zero sentinel filtering or activation-code check. It pulls the first disabled `auth_user` row and passes it to Level-1 `self.s3_verify_user(user)` at `L1746`:
   ```python
   # modules/core/aaa/auth.py:L1734-1751
   key = request.args[-1]
   utable = settings.table_user
   query = (utable.registration_key == key)
   user = current.db(query).select(limitby=(0, 1)).first()
   ...
   approved = self.s3_verify_user(user)           # -> Level 1 (C1)
   if approved:
       user = Storage(utable._filter_fields(user, id=True))
       self.login_user(user)                      # -> Level 1 (C2)
   ```
4. **Level 1 (`C1` — `modules/core/aaa/auth.py:L2651–2673`):** Inside `s3_verify_user()`, whenever `registration_requires_approval` is `False` or no approver exists, execution enters the `else:` branch. It sets `approved = True` and calls Level-2 `self.s3_approve_user(user)` at **`L2673`**.
5. **Level 2 (`C9` — `modules/core/aaa/auth.py:L2843–2876`) → Level 3 (`C15`):** `s3_approve_user()` links the person record (`L2843`), triggers `s3_auth_user_register_onaccept()` (`L2850`), and **overwrites `registration_key` to `""` at `L2857`**, silently re-enabling the disabled account. It then sends a welcome email via Level-3 `self.s3_send_welcome_email()` at `L2876`:
   ```python
   # modules/core/aaa/auth.py:L2856-2876
   # Allow them to login (enable the account)
   db(utable.id == user_id).update(registration_key="")
   ...
   self.s3_send_welcome_email(user, password)     # -> Level 3 (C15)
   ```
   Control returns `approved = True` to `verify_email()` at `L1751`. There, `self.login_user(user)` (`C2`) logs the attacker directly into the re-enabled account without credentials.

---

#### 2. Likely False Positives (FPIS) in CIS

| CIS ID | Component | Why It Is a Likely False Positive |
| :--- | :--- | :--- |
| **C6** | `AuthS3.reset_password()` & `request_reset_password()` (`modules/core/aaa/auth.py:L978–1151`) | Tool 2 surfaced these methods because they read or clear `registration_key` (`L1022`, `L1054`, `L1135`). However, both explicitly reject sentinel values at `L1022–1023` and `L1135` via `if key in ("pending", "disabled", "blocked")` and look up accounts using `reset_password_key`, not `registration_key`. Storing SHA-512 hashes for unverified email tokens leaves password reset unaffected. |
| **C11** | `AccountLockingMixin.unlock_user()` (`modules/core/aaa/lock.py:L122–146`) | Tool 1 surfaced this method because `login_user()` at `L1183` calls `self.unlock_user(user)`. Inspection of `lock.py:L131–137` proves it updates only `{"locked": False, "failed_attempts": 0, "locked_until": None}` and never reads or writes `registration_key`. |
| **C14** | `RLP/controllers.py :: verify_email` (`L1144`) & `RLPPTM/controllers.py :: verify_email` (`L1554`) | Tool 2 (`verify_email` and `registration_key` matches) and Tool 3 (`RLPPTM` co-change) surfaced these two controllers. Both subclasses override the full verification flow via `CustomController` and **already** compute `register.keyhash(key, code)` (`RLP:L390`, `L1206`; `RLPPTM:L1002`, `L1616`), sharing only the unchanged `auth_settings.verify_email_next` redirect URL. |

---

#### 3. Likely Missing Items (Possible DIS)

Distinct from the **Actual DIS** verified against commit `1b8433842` in Subsection 4 (`0` missed Python/code files), static AST and grep tracing cannot fully resolve **4 potential / dynamic DIS risks** in Eden — all 4 items below are **`[AI-suggested, verified against 1b8433842~1]`**:

1. **Runtime resource customization hook (`modules/core/aaa/auth.py:L1730`):** `current.deployment_settings.customise_resource("auth_user")` dynamically loads template-registered callbacks by string name (`"auth_user"`). Static AST call-graph tools cannot see any template callback that expects `verify_email()` to complete on a single `GET` without a form post.
2. **Dynamic web2py view resolution (`controllers/default.py:L1128`, `L1137–1143`):** `user()` assigns `response.view = "default/user.html"` as a string at `L1128`, then probes `modules/templates/<template>/views/user.html` at runtime via `os.path.exists()` across `L1137–1143`. Any template overriding `views/user.html` without a fallback `{{else:}} {{=form}}` block can break rendering of the new activation-code form.
3. **Internationalisation catalogs (`languages/*.py`):** The fix introduces new user-facing strings — `"Confirm Registration"`, `"Missing registration key"`, `"Registration not found"`, and the updated `messages.verify_email` containing `%(code)s`. Code-dependency tools never surface the corresponding translation updates in `languages/*.py`.
4. **Missing automated unit tests (`modules/unit_tests/core/aaa/auth.py`):** Although 7 test classes exist in `modules/unit_tests/core/aaa/auth.py`, **0** test `register()` or `verify_email()`. Dependency tools therefore discover no test-file coupling even though regression tests should be added.

---

#### 4. Post-Analysis Validation Against Ground-Truth Fix Commit `1b8433842` (AIS)

Comparing the pre-change **CIS** ($\text{SIS} \subseteq \text{CIS}$, 19 estimated components) against the actual merged fix commit `1b8433842` (`4 files changed, 131 insertions(+), 41 deletions(-)`):

| File in Ground-Truth Commit `1b8433842` (AIS) | Diff | In Pre-Change CIS? | Evaluation |
| :--- | :---: | :---: | :--- |
| `modules/core/aaa/auth.py` | `+118 / -30` (`148` lines) | **Yes (`SIS-1`, `SIS-2`)** | **True Positive** — modified `messages.verify_email`, `register()`, `verify_email()`, and added static `keyhash(key, code)` using `CRYPT(key=key, digest_alg="sha512", salt=None)`. |
| `controllers/default.py` | `+5 / -10` (`15` lines) | **Yes (`SIS-3`)** | **True Positive** — removed the `L1017–1025` raw-key pre-lookup and added `elif arg == "verify_email":` calling `auth.verify_email()`. |
| `views/auth/verify_email.html` | `+7 / -0` (new file) | **Yes (`C8`, Level 1)** | **True Positive (with hygiene note)** — `C8` flagged the view layer as `modify`. However, `controllers/default.py:L1128` still sets `response.view = "default/user.html"`, leaving `views/auth/verify_email.html` with **0 references** in `git grep` across `1b8433842`. |
| `VERSION` | `+1 / -1` (`2` lines) | Outside $\text{CIS}$ (release noise) | Standard Eden version bump present in 30/38 `auth.py` commits; not a code component. |

**Accuracy Summary:** **100% (3/3)** of actual modified code and view files in commit `1b8433842` were captured inside the **CIS** (`SIS-1`–`SIS-3` at Level 0 plus `C8` at Level 1). **Actual DIS** ($\text{AIS} - \text{CIS}$) is **`0` missed Python/code files** — only the routine `VERSION` metadata bump sits outside the CIS — which is distinct from the **4 potential / dynamic DIS risks** documented in Subsection 3. In addition, **no database migration** was needed (confirming `SIS-4`), and **all 3 likely FPIS items (`C6`, `C11`, `C14`)** along with the remaining untouched retest-only CIS candidates required no modification in the real fix.

---

### B5. Effort, risk and tool reflection

#### Effort Estimate

* **Components to modify:** **4 components across 3 files** require direct code or view edits — in `modules/core/aaa/auth.py`, `SIS-1` for `AuthS3.verify_email()` + `keyhash()` and `SIS-2` for `AuthS3.register()` + `__init__()`; in `controllers/default.py`, `SIS-3` for `user()`; and in the view layer, Level-1 `C8` for `views/auth/verify_email.html` and `views/default/user.html`. Alongside these edits, `SIS-4` (`auth_user.registration_key`) changes only its stored value format and requires no schema migration because `length=512` already fits SHA-512 output.
* **Components to retest only:** **14 ripple-level CIS components** require regression testing — 7 at Ripple Level 1, 6 at Ripple Level 2, and 1 at Ripple Level 3. Deprioritizing the 3 likely FPIS items (`C6`, `C11`, `C14`) narrows this set to **11 priority regression targets**.
* **Estimated effort:** **~1–2 developer-days** in total. Implementation takes ~0.5 day because `RLP` and `RLPPTM` already provide a proven `keyhash(key, code)` reference inside the repository. The remaining ~0.5–1.5 days cover end-to-end manual verification across templates and writing new unit tests for `register()` and `verify_email()` in `modules/unit_tests/core/aaa/auth.py`.

#### Risk Rating: `Medium`

* **Why not `High`:** The structural blast radius is bounded to a single leaf authentication endpoint (`verify_email`), and no database schema migration is required. All existing `registration_key` sentinel contracts (`""`, `None`, `"disabled"`, `"pending"`, `"blocked"`) remain intact across all 24 files that read or filter the column.
* **Why not `Low`:** The change sits directly on the security-critical authentication and onboarding path and currently has **0 existing unit tests** covering `register()` or `verify_email()`. Moving from one-click `GET` verification to a two-step activation-code `POST` form invalidates any pending pre-upgrade verification emails still in user inboxes, and interacts with web2py's dynamic template hooks (`views/user.html` and `customise_resource("auth_user")`).

#### Tool Reflection

| Tool Used (B2) | Concrete Strength | Concrete Limitation |
| :--- | :--- | :--- |
| **Tool 1: Python `ast` Static Call-Graph & Inheritance Analyzer** | Deterministically extracted exact line-level `self.*` call chains across 3 ripple depths (`verify_email` → `s3_verify_user` → `s3_approve_user` → `s3_send_welcome_email`). It also proved `AuthS3`'s exact inheritance from `AccountLockingMixin` and `gluon.tools.Auth`. | Blind to web2py runtime globals and string-based dispatch. With `0` imports of `auth.py`, it missed the `controllers/default.py:L1121` → `AuthS3.verify_email()` link through `form = auth()`, dynamic `customise_resource("auth_user")` hooks, and template views. |
| **Tool 2: `git grep` Static Data-Dependency Search** | Exposed every cross-module reader and writer of `auth_user.registration_key` (97 matches across 24 files). This pinpointed both the root-cause writer (`account.py:L92`) and the in-repo `keyhash()` pattern already working in `RLP` and `RLPPTM`. | Purely lexical with no control-flow or semantic filtering. It surfaced false-positive candidates — `C6` (`reset_password`) and `C14` (`RLP`/`RLPPTM`) — that share an identifier name without being impacted by the change. |
| **Tool 3: `git log` Co-Change & `git blame` Provenance Analysis** | Uncovered non-obvious configuration, view, and admin coupling (`s3cfg.py`, `controllers/admin.py`, `00_settings.py`, `views/*`) invisible to call graphs. Complementarily, `git blame` revealed the 2012–2016 provenance behind the unfixed vulnerability. | High co-change noise from routine release bumps (`VERSION`, `languages/de.py`) and large bulk commits. History also breaks across file renames (`modules/s3/s3aaa.py` → `modules/core/aaa/auth.py` in Nov 2021) unless tracked explicitly. |
| **Tool 4: AI Coding Assistant** *(declared supplementary aid)* | Rapidly cross-referenced indirect template files (`C13`, `C14`) and dynamic web2py hooks (`customise_resource("auth_user")`, runtime `views/user.html` resolution, and template `maintenance.py` scripts) that single-pass static scripts miss. | Can suggest false positives or hallucinate dependency links if left unchecked, requiring strict line-by-line verification against `1b8433842~1`. Programmatically formatted outputs and diagrams also do not substitute for raw local screenshots without explicit disclosure. |
