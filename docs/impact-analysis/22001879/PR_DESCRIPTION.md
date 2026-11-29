# CR #7: Prevent Disabled Users from Re-Enabling Accounts via Guessable Email-Verification Keys (Issue #14)

| Field | Value |
| :--- | :--- |
| **Repository / Fork** | [`sahana/eden`](https://github.com/sahana/eden) (fork: `kimimhdzr/eden`) |
| **Branch** | `assignment_22001879` |
| **Matric No.** | `22001879` |
| **Issue Tracker Link** | https://github.com/sahana/eden/issues/14 |
| **Pre-Change Baseline Analysed** | `1b8433842~1` (`4efe6b235`) |
| **Ground-Truth Fix Commit (B4 only)** | `1b8433842` (*"Modify email verification process to prevent key guessing"*) |

> **Methodological Note:** Because Issue #14 is a closed issue already merged on `master` in commit `1b8433842`, all pre-change code inspection, static analysis, data-dependency tracing, and version-history co-change queries in Parts A and B1–B3 were executed strictly against the pre-fix parent commit `1b8433842~1` (`4efe6b235`). Commit `1b8433842` is excluded from estimation and referenced solely in **B4** as the ground-truth Actual Impact Set (AIS) to validate the accuracy of the estimate.

<!-- All referenced screenshots and graphs are committed under docs/impact-analysis/22001879/ on branch assignment_22001879. -->

---

## Part A: Impact Analysis in the Maintenance Process

### A1. Describe and classify the CR

**Change Request Summary ([Issue #14](https://github.com/sahana/eden/issues/14)):**
On pre-fix Sahana Eden (`1b8433842~1`), the email-verification endpoint matches `auth_user.registration_key` directly against the URL path argument, allowing a disabled user or attacker to pass a guessable status sentinel (such as `"disabled"`) in `/default/user/verify_email/disabled` to clear the sentinel, re-enable the account, and log straight in. The CR replaces direct raw-key verification with a two-part confirmation flow that hashes the URL key together with a separate emailed activation code (`keyhash(key, code)`), preventing status sentinels stored in `registration_key` from ever matching a verification request.

**Classification (ISO/IEC 14764):** **Corrective maintenance**

**Justification:**
This change fixes a live, exploitable authentication and authorization defect in deployed software where disabled accounts violate the security requirement that disabled users must not be able to authenticate or self-reactivate. It is not *adaptive* because no external OS, framework, or regulatory environment changed; it is not *perfective* because it corrects broken access-control behaviour rather than adding a requested UX or performance enhancement; and it is not *preventive* because the vulnerability is an active, reproducible exploit rather than a latent structural flaw in currently working code.

---

### A2. Position impact analysis in the maintenance process

In **ISO/IEC 14764**, impact analysis takes place inside the **Problem and Modification Analysis** process — specifically the **Analysis** activity — which corresponds directly to **Phase 2: Analysis** in **IEEE 1219**. It runs immediately after *Problem/Modification Identification, Classification, and Prioritization* and strictly before *Design* and *Modification Implementation*.

* **Inputs received for CR #7:**
  * The classified and prioritized Modification Request for [Issue #14](https://github.com/sahana/eden/issues/14) (a high-priority corrective security defect affecting account disabling and email verification).
  * The pre-fix system baseline at `1b8433842~1` (`4efe6b235`), including the authentication codebase (`modules/core/aaa/auth.py`, `controllers/default.py`), the `auth_user` table definition, deployment configuration (`models/00_settings.py`, `modules/s3cfg.py`), and repository commit history.
  * Operational constraints: valid new-user email verification, administrator disable/enable workflows, and existing deployment templates (`default`, `RLP`, `RLPPTM`, `BETRA`, `GIMS`, `MRCMS`) must keep working without breaking existing accounts or requiring downtime-inducing schema migrations.

* **Decisions supported for CR #7:**
  * **Technical feasibility without schema migration:** Confirming that `auth_user.registration_key` already has `length=512` (`modules/core/aaa/auth.py:L310–312`), so storing a SHA-512 hash requires no database DDL migration.
  * **Modification vs. regression scope:** Separating the 4 components that must be edited (`auth.py`, `controllers/default.py`, and the confirmation form view) from the 14 downstream/coupled components that only need regression testing.
  * **Effort, risk, and release approval:** Quantifying developer effort (~1–2 days) and rollout risk (`Medium`, notably invalidating pre-existing one-click verification links) so maintainers can make an informed go/no-go decision before entering *Design* and *Modification Implementation*.

---

### A3. Define the impact sets

* **Starting Impact Set (SIS):** The initial set of components identified directly from the change request as requiring modification (or serving as the direct data anchor) before tracing outward dependencies.
  * *For CR #7:* `AuthS3.verify_email()` (`modules/core/aaa/auth.py:L1721–1756`), `AuthS3.register()` & `AuthS3.__init__()` (`modules/core/aaa/auth.py:L195, L1573, L1601–1618`), `controllers/default.py :: user()` (`L1017–1025, L1118–1121`), and the `auth_user.registration_key` column (`modules/core/aaa/auth.py:L310–312`).

* **Candidate Impact Set (CIS):** The estimated set of additional components potentially affected by changing the SIS, assembled by tracing call, data, inheritance, configuration, and co-change dependencies prior to editing code.
  * *For CR #7:* 15 candidate components (`C1`–`C15`) across Ripple Levels 1–3 spanning `auth.py`, `account.py`, `lock.py`, `gluon.tools.Auth`, `models/00_settings.py`, `modules/s3cfg.py`, `views/default/user.html` / `views/auth/verify_email.html`, `controllers/admin.py`, and template configs/controllers/maintenance scripts.

* **Actual Impact Set (AIS):** The real set of components that are actually modified (or genuinely impacted) once implementation and testing are completed.
  * *For CR #7:* The 3 code/view files modified in fix commit `1b8433842` — `modules/core/aaa/auth.py`, `controllers/default.py`, and `views/auth/verify_email.html` (plus release metadata file `VERSION`).

* **False Positive Impact Set (FPIS = CIS − AIS):** Components predicted in the CIS that turn out to be unaffected and require no modification during implementation.
  * *For CR #7:* `AuthS3.reset_password()` / `request_reset_password()` (`C6`), `AccountLockingMixin.unlock_user()` (`C11`), and the custom template controllers `RLP/controllers.py` & `RLPPTM/controllers.py` (`C14`), which share the column or method name but need no changes.

* **Discovered Impact Set (DIS = AIS − CIS):** Components that turn out to be genuinely affected during implementation or testing even though they were missed by initial dependency tracing.
  * *For CR #7:* Dynamically resolved or non-code artifacts invisible to static Python analysis, including runtime `customise_resource("auth_user")` hooks (`auth.py:L1730`), dynamic template `views/user.html` overrides (`default.py:L1137–1143`), `languages/*.py` i18n catalog entries for new UI prompts/errors, and missing unit tests in `modules/unit_tests/core/aaa/auth.py`.

---

### A4. Traceability versus dependency analysis

**Traceability analysis** follows explicit, documented cross-artifact links maintained across the software lifecycle — mapping requirements (SRS/user stories) to architecture/design specifications, source modules, and test cases. **Dependency analysis**, by contrast, inspects technical relationships directly inside the repository — call graphs, class inheritance, shared database columns/configuration bindings, and historical version-control co-changes — without relying on external documentation.

**Method chosen for CR #7:** **Dependency analysis.**

**Justification from the Sahana Eden repository:**
Sahana Eden is a ~15-year-old legacy web2py codebase with no maintained requirements-to-code traceability matrix. Specifically:
1. **No design specs for internal auth contracts:** The Sphinx documentation under `docs/` covers high-level deployment and developer guidance only; it does not document the internal sentinel conventions stored in `auth_user.registration_key` (`""`, `None`, `"disabled"`, `"pending"`, `"blocked"`, `"rejected"`).
2. **Sparse test traceability:** Only ~8 of ~40 domain modules have unit tests, and `modules/unit_tests/core/aaa/auth.py` contains 7 test classes (`AuthUtilsTests`, `SetRolesTests`, `RoleAssignmentTests`, `RecordOwnershipTests`, `RecordApprovalTests`, `RealmEntityTests`, `LinkToPersonTests`) with **0 tests** covering `register()` or `verify_email()`.
3. **Organic historical evolution:** `git blame` on `modules/core/aaa/auth.py:L1721–1756` shows `verify_email()` was patched piecemeal from 2012 through 2021 without linked specification artifacts.

Because upstream requirements and test links do not exist for this flow, source-level static analysis, data-dependency tracing, and git co-change mining are the only reliable way to bound the blast radius.

---

## Part B: Performing the Impact Analysis

### B1. Identify the SIS

Four direct starting items (`SIS-1`–`SIS-4`: 3 code components across 2 files + 1 database column data anchor) were identified on the pre-fix baseline `1b8433842~1` (`4efe6b235`):

| ID | Component (File Path & Symbol) | Pre-Fix Lines (`1b8433842~1`) | Expected Direct Change | How Found |
| :--- | :--- | :--- | :--- | :--- |
| **SIS-1** | `modules/core/aaa/auth.py` :: `AuthS3.verify_email()` *(+ new `keyhash()` helper)* | `L1721–1756` | Replace direct `utable.registration_key == request.args[-1]` GET lookup with an activation-code confirmation form (`POST`) that verifies `utable.registration_key == self.keyhash(key, code)` and rejects missing/unmatched keys cleanly. | Read [Issue #14](https://github.com/sahana/eden/issues/14), traced route `/default/user/verify_email/<key>` from `controllers/default.py:L1121` (`auth()`) to `AuthS3.verify_email()`, and confirmed definition via `git grep -n "def verify_email"`. |
| **SIS-2** | `modules/core/aaa/auth.py` :: `AuthS3.register()` & `AuthS3.__init__()` (`messages.verify_email`) | `L195`, `L1573`, `L1601–1618` | Generate both a URL `key` (`uuid4`) and an activation `code`, store `self.keyhash(key, code)` as `utable.registration_key.default` instead of raw `str(uuid4())` (`L1573`), and include `%(code)s` in `messages.verify_email` (`L195`, `L1608–1610`). | Keyword search (`git grep -n "registration_key"` and `"verify_email"`) located where `registration_key` defaults are generated and where the verification email template is formatted and dispatched. |
| **SIS-3** | `controllers/default.py` :: `user()` | `L1017–1025`, `L1118–1121` | Remove the unguarded pre-lookup (`utable.registration_key == key` at `L1017–1025`, which cannot match a hashed key before the activation code is submitted) and add an explicit `elif arg == "verify_email":` branch calling `auth.verify_email()` with a page title instead of falling through to `else: form = auth()` (`L1121`). | Traced the web2py HTTP URL `/eden/default/user/verify_email/<key>` directly to the `default` controller's `user()` action. |
| **SIS-4** *(Data Anchor)* | `DB: auth_user.registration_key` (`modules/core/aaa/auth.py` :: `AuthS3.define_tables()`) | `L310–312` (`length=512`) | **Stored value format only (no schema/DDL migration):** unverified rows change from a 36-char UUID string to a SHA-512 `CRYPT` hash (~135 chars), which fits inside the existing `length=512` column while leaving sentinel values (`"disabled"`, `"pending"`, `"blocked"`, `""`, `None`) untouched. | Searched `Field("registration_key"` in `modules/core/aaa/auth.py` to check column length, nullability, and defaults before designing the token format. |

---

### B2. Dependency analysis with tools

Three complementary techniques were run against pre-fix commit `1b8433842~1` (`4efe6b235`): (1) a **Python `ast` static analyzer** for inheritance, imports, and multi-hop call graphs; (2) **`git grep` static data-dependency tracing** for all reads/writes of `registration_key` and `verify_email`; and (3) **`git log` / `git blame` version-history analysis** for co-change coupling and code provenance.

#### Tool 1 (Static Analysis Tool): Python `ast` Call-Graph, Inheritance & Import Analyzer

**Command run on `1b8433842~1`:**
```bash
python3 /tmp/run_ast_analysis.py /tmp/eden-cr7-prefix
```

![Tool 1: Python AST Static Analyzer output on pre-fix commit 1b8433842~1](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b2_tool1_static_ast_callgraph.png)

**What the output shows:**
1. **Inheritance & module imports (`modules/core/aaa/auth.py`):** `class AuthS3(AccountLockingMixin, Auth)` (`L58–5628`, 76 methods) inherits from web2py's `gluon.tools.Auth` (`L43`) and Eden's `.lock.AccountLockingMixin` (`L53`), while importing `.permissions.S3Permission` (`L54`) and `.consent.ConsentTracking` (`L55`).
2. **Multi-hop static call graph from `AuthS3.verify_email()` (`L1721–1756`):**
   * **Level 1 (`verify_email` direct `self.*` calls):** `self.s3_verify_user()` (`L1746` → `AuthS3:L2624`), `self.login_user()` (`L1751` → `AuthS3:L1154`), and inherited `self.log_event()` (`L1754` → `gluon.tools.Auth`).
   * **Level 2:** `s3_verify_user()` invokes `s3_approver()` (`L2649`), `s3_link_user()` (`L2672`), `s3_approve_user()` (`L2673`), and `s3_approve_user_message()` (`L2713`); `login_user()` invokes `s3_set_roles()` (`L1177`), `set_cookie()` (`L1180`), `AccountLockingMixin.unlock_user()` (`L1183` → `lock.py:L122`), and `s3_logged_in_person()` (`L1226`).
   * **Level 3:** `s3_approve_user()` invokes `get_system_roles()` (`L2786`), `s3_link_user()` (`L2843`), `s3_auth_user_register_onaccept()` (`L2850`), and `s3_send_welcome_email()` (`L2876`), alongside `s3_link_user`'s link helpers (`L2899–2920`) and `lock.py::unlock_user:L146` → `send_user_unlocked_email()`.
3. **Shared calls from `AuthS3.register()` (`L1357–1648`):** Shares direct Level-1 calls to `s3_verify_user()` (`L1622`), `login_user()` (`L1597, L1630`), `set_cookie()` (`L1633`), `log_event()` (`L1636`), `s3_approve_user()` (`L1585`, only for the 1st-user auto-approve path), and `s3_send_welcome_email()` (`L1599`).
4. **Web2py dynamic-dispatch blind spot in `controllers/default.py :: user()` (`L1010–1159`):** Out of 17 imports in `controllers/default.py`, **0** import `AuthS3` or `core.aaa.auth`, and `'auth'` is bound locally/imported = `False`. At `L1119–1121`, `form = auth()` invokes a web2py execution-environment global (`gluon.tools.Auth.__call__`), proving why purely static import/call graphs miss the `controllers/default.py:L1121 -> AuthS3.verify_email()` dispatch edge.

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
1. **`verify_email` symbol footprint — 38 total matches across 5 files:** `controllers/default.py` (4), `models/00_settings.py` (1), `modules/core/aaa/auth.py` (11), `modules/templates/RLP/controllers.py` (11), and `modules/templates/RLPPTM/controllers.py` (11). This immediately surfaces the configuration link `models/00_settings.py:L191` (`auth_settings.verify_email_next = URL(c="default", f="index")`) and two template-specific `verify_email(CustomController)` overrides (`RLP:L1144`, `RLPPTM:L1554`).
2. **`registration_key` data-dependency footprint — 97 total matches across 24 files** (with **12 active WRITEs** and **32 active READs** across the 6 primary files inspected):
   * **Root-cause writer:** `modules/core/methods/account.py:L92` writes `db(table.id == user_id).update(registration_key = "disabled")` in `disable_user()`, while `enable_user()` checks `!= "disabled"` (`L110`) and clears it to `None` (`L114`).
   * **Core auth readers/writers (`modules/core/aaa/auth.py`):** `login_bare()` / `login()` (`L535, L744, L747, L750`), `reset_password()` / `request_reset_password()` (`L1022, L1054, L1135`), `register()` (`L1573`), `verify_email()` (`L1736`), `s3_verify_user()` (`L2653` writes `"pending"`, `L2655`), `s3_approve_user()` (`L2857` writes `""`), and `s3_set_roles()` (`L3994`).
   * **Admin & maintenance consumers:** `controllers/admin.py` contains **16 matches** (`L148, L192, L270, L302` filtering `"disabled"` and active keys), and 5 template purge scripts (`modules/templates/{BETRA,GIMS,MRCMS,RLP,RLPPTM}/maintenance.py`) select unverified accounts via `~(utable.registration_key.belongs("", "disabled", "blocked", "pending"))` — an invariant that remains valid for hashed keys.
   * **In-repo reference pattern discovered:** Both `RLP/controllers.py` (`L390, L1206`) and `RLPPTM/controllers.py` (`L1002, L1616, L2131`) **already implement `keyhash(key, code)`** independently, proving the target fix pattern is established in Eden and that those two templates will not be broken by changing `AuthS3`.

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
1. **`modules/core/aaa/auth.py` co-change profile (38 commits, `2021-11-11` .. pre-CR #7; excluding noise `VERSION` [30] and `languages/de.py` [4]):**
   * Strongest co-change partners: `modules/s3cfg.py` (**13 / 34.2%**), `modules/s3db/org.py` (**8 / 21.1%**), `modules/s3db/pr.py` (**8 / 21.1%**), and `controllers/admin.py` (**6 / 15.8%**).
   * CR #7-relevant co-changes: `controllers/default.py` (**3 / 7.9%**), `models/00_settings.py` (**2 / 5.3%**), `modules/templates/RLPPTM/controllers.py` (**2 / 5.3%**), `modules/core/aaa/lock.py` (**1 / 2.6%**), and `modules/core/methods/account.py` (**1 / 2.6%**).
2. **`controllers/default.py` co-change profile (last 25 commits, `2021-07-23` .. pre-CR #7; excluding `VERSION` [21] and `languages/de.py` [3]):**
   * Top coupled partners: `modules/s3cfg.py` (**12 / 48.0%**), `controllers/admin.py` (**9 / 36.0%**), `models/00_settings.py` (**5 / 20.0%**), `modules/templates/RLPPTM/controllers.py` (**5 / 20.0%**), and `modules/core/aaa/auth.py` (**3 / 12.0%**, plus 3 earlier commits under its pre-Nov-2021 path `modules/s3/s3aaa.py`, and `views/*` templates in **8 / 25** commits). This corroborates the hidden coupling between `default.py`, settings, admin user management, and views.
3. **`git blame` provenance:**
   * `controllers/default.py:L1016–1025` was last modified on **2020-01-27** (`187f7853d8`, Fran Boon) solely to restore `session.s3.language` before verification, duplicating the raw `registration_key == key` query.
   * The core `AuthS3.verify_email()` lookup and approval sequence (`modules/core/aaa/auth.py:L1734–1756`) dates back to **2012–2016** (`8933169`, `3ca29fd`, `054b723`, `da702b2`, `99740b7`, `3377ce8` under `s3/s3aaa.py`; only moved/reformatted in `70ce24c` on `2021-11-11`). That ~9.5-year hiatus since its last logic edit (and >13 years since its 2012 query) explains why legacy one-click raw-key verification remained in core Eden even after newer templates (`RLP`, `RLPPTM`) had already adopted hashed activation codes.

---

### B3. Build the CIS with ripple levels

Combining Tools 1–3 yields **15 candidate components (`C1`–`C15`)** radiating from `SIS-1`–`SIS-4` across Ripple Levels 1–3 (**1 `modify`**, **14 `retest only`**):

| Component | Dependency Type | Ripple Level | How Found | Action |
| :--- | :--- | :---: | :--- | :--- |
| **C1:** `modules/core/aaa/auth.py` :: `AuthS3.s3_verify_user()` (`L2624–2757`, writes `"pending"` at `L2653`) | `call`, `data` | 1 | Tool 1 (AST call graph: `verify_email:L1746`, `register:L1622`) & Tool 2 (`git grep registration_key`: `L2653, L2655`) | retest only |
| **C2:** `modules/core/aaa/auth.py` :: `AuthS3.login_user()` (`L1154–1240`, session login) | `call` | 1 | Tool 1 (AST call graph: `verify_email:L1751`, `register:L1597, L1630`) | retest only |
| **C3:** `gluon.tools.Auth` :: `__call__()` & `log_event()` (inherited base class dispatch/log) | `inheritance`, `call` | 1 | Tool 1 (AST inheritance `auth.py:L43, L58` & calls `L1754, L1636`; runtime `auth()` at `default.py:L1121`) | retest only |
| **C4:** `modules/core/methods/account.py` :: `ManageUserAccount.disable_user()` & `enable_user()` (`L68–120`, writes `"disabled"` at `L92`) | `data`, `co-change` | 1 | Tool 2 (`git grep registration_key`: `L92, L110, L114`) & Tool 3 (`git log` co-change: 1/38 with `auth.py`) | retest only |
| **C5:** `modules/core/aaa/auth.py` :: `AuthS3.login()` & `login_bare()` (`L515–543`, `L561–894`, reads `registration_key`) | `data` | 1 | Tool 2 (`git grep registration_key`: `L535, L744, L747, L750`) | retest only |
| **C6:** `modules/core/aaa/auth.py` :: `AuthS3.reset_password()` & `request_reset_password()` (`L978–1151`, guards `"disabled"`) *(FPIS?)* | `data` | 1 | Tool 2 (`git grep registration_key`: `L1022, L1054, L1135`) | retest only |
| **C7:** `models/00_settings.py` (`L174, L191`) & `modules/s3cfg.py` (`L731–732`) (`verify_email_next`, `registration_requires_verification`) | `configuration`, `co-change` | 1 | Tool 2 (`git grep verify_email`: `00_settings.py:L191`) & Tool 3 (`s3cfg.py` 13/38 [34.2%] & 12/25 [48.0%]; `00_settings.py` 2/38 & 5/25) | retest only |
| **C8:** `views/default/user.html` & `views/auth/verify_email.html` (form view rendered by `controllers/default.py:L1128`) | `configuration`, `co-change` | 1 | Tool 1 (AST inspection of `default.py::user()`) & Tool 3 (`views/*` in 8/25 commits with `default.py`) + manual view inspection (`L1128`) | **modify** |
| **C9:** `modules/core/aaa/auth.py` :: `AuthS3.s3_approve_user()` (`L2760–2876`, clears `registration_key=""` at `L2857`) | `call`, `data` | 2 | Tool 1 (AST call graph: `C1` `s3_verify_user:L2673 -> s3_approve_user`) & Tool 2 (`git grep registration_key`: `L2857`) | retest only |
| **C10:** `modules/core/aaa/auth.py` :: `s3_approver()`, `s3_link_user()`, `s3_approve_user_message()` (`L3569`, `L2879`, `L2582`) | `call` | 2 | Tool 1 (AST call graph: `C1` `s3_verify_user:L2649, L2672, L2713`) | retest only |
| **C11:** `modules/core/aaa/auth.py` :: `s3_set_roles()` (`L3966`) & `modules/core/aaa/lock.py` :: `AccountLockingMixin.unlock_user()` (`L122`) *(FPIS?)* | `call`, `inheritance` | 2 | Tool 1 (AST call graph: `C2` `login_user:L1177, L1183` & Mixin `L53, L58`), Tool 2 (`auth.py:L3994`), & Tool 3 (`lock.py` 1/38 with `auth.py`) | retest only |
| **C12:** `controllers/admin.py` :: `user()` (`L148–304`, 16 `registration_key` queries) | `data`, `co-change` | 2 | Tool 2 (`git grep registration_key`: 16 matches, `L148–302`) & Tool 3 (`git log` co-change: 6/38 [15.8%] with `auth.py`, 9/25 [36.0%] with `default.py`) | retest only |
| **C13:** `modules/templates/default/config.py` (`L40`) & `modules/templates/{BETRA,GIMS,MRCMS,RLP,RLPPTM}/maintenance.py` (unverified purge queries) | `configuration`, `data` | 2 | Tool 2 (`git grep registration_key` across 5 template `maintenance.py` purge filters) & config inspection (`default/config.py:L40`) | retest only |
| **C14:** `modules/templates/RLP/controllers.py` :: `verify_email` (`L1144`) & `modules/templates/RLPPTM/controllers.py` :: `verify_email` (`L1554`) *(FPIS?)* | `configuration`, `co-change` | 2 | Tool 2 (`git grep verify_email`: 11 matches each; `registration_key`: 4 & 14) & Tool 3 (`RLPPTM/controllers.py` 2/38 [5.3%] & 5/25 [20.0%]) | retest only |
| **C15:** `modules/core/aaa/auth.py` :: `s3_send_welcome_email()` (`L3634`) & `s3_auth_user_register_onaccept()` (`L2482`) | `call` | 3 | Tool 1 (AST call graph: `C9` `s3_approve_user:L2876, L2850`) | retest only |

> **Level-2 classification note for `C9` (`AuthS3.s3_approve_user()`):** Along the CR #7 email-verification execution path, `s3_approve_user()` is strictly **Ripple Level 2** (`verify_email:L1746 -> s3_verify_user:L2673 -> s3_approve_user`). Although Tool 1 also sees a static call from `register:L1585`, that branch only executes when the very first admin user registers (`len(users) == 1`) and email verification is bypassed entirely.

![B3 Ripple-Effect Call and Dependency Graph for CR #7](https://raw.githubusercontent.com/kimimhdzr/eden/assignment_22001879/docs/impact-analysis/22001879/b3_cis_ripple_graph.png)

*Figure B3: Ripple-effect dependency graph across four swimlanes — **SIS (Level 0)**, **Ripple Level 1** (8 CIS components: 1 `MODIFY`, 7 `RETEST`), **Ripple Level 2** (6 CIS components: all `RETEST`), and **Ripple Level 3 + Possible DIS** (1 CIS component + 4 unresolved dynamic/hidden items). Edges are color-coded by dependency type (blue = call, dashed green = data, dashed purple = inheritance/mixin, dash-dot brown = config/view/co-change), with the **bold red path** tracing the hand-walked exploit chain from B4 (`SIS-3 -> SIS-1 -> C1 -> C9 -> C15`) and orange `FPIS?` badges flagging likely false positives (`C6`, `C11`, `C14`).*

---

### B4. Check your estimate

#### 1. Manual Code Walkthrough (SIS → Level 1 → Level 2 → Level 3)

Tracing the concrete exploit request `GET /eden/default/user/verify_email/disabled` by hand on pre-fix commit `1b8433842~1` confirms why the defect exists and proves the Level-2/Level-3 ripple chain:

1. **Precondition (`C4` — `modules/core/methods/account.py:L92`):** An administrator disables a user account, writing the literal string `"disabled"` into the same column used for email-verification keys:
   ```python
   # modules/core/methods/account.py:L92
   db(table.id == user_id).update(registration_key = "disabled")
   ```
2. **Entry Point (`SIS-3` — `controllers/default.py:L1017–1025, L1118–1121`):** The attacker requests `/eden/default/user/verify_email/disabled`. `user()` extracts `key = "disabled"`, matches the disabled user in the unguarded pre-lookup (`L1020`), sets `session.s3.language`, and falls through to `auth()` (`L1121`), which dispatches dynamically via inherited `gluon.tools.Auth.__call__()` (`C3`) into `AuthS3.verify_email()`:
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
3. **Vulnerable Verification (`SIS-1` — `modules/core/aaa/auth.py:L1734–1751`):** `AuthS3.verify_email()` repeats the raw equality check `utable.registration_key == key` with zero sentinel filtering or activation-code check, pulls the first disabled `auth_user` row, and calls Level-1 `self.s3_verify_user(user)` (`L1746`):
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
4. **Level 1 (`C1` — `modules/core/aaa/auth.py:L2651–2673`):** In `s3_verify_user()`, when `registration_requires_approval` is `False` (or no approver exists), execution enters the `else:` branch, sets `approved = True`, and calls Level-2 `self.s3_approve_user(user)` at **`L2673`**.
5. **Level 2 (`C9` — `modules/core/aaa/auth.py:L2843–2876`) → Level 3 (`C15`):** `s3_approve_user()` links the person record (`L2843`), triggers `s3_auth_user_register_onaccept()` (`L2850`), **overwrites `registration_key` to `""` at `L2857`** (silently re-enabling the disabled account!), and sends a welcome email via Level-3 `self.s3_send_welcome_email()` (`L2876`):
   ```python
   # modules/core/aaa/auth.py:L2856-2876
   # Allow them to login (enable the account)
   db(utable.id == user_id).update(registration_key="")
   ...
   self.s3_send_welcome_email(user, password)     # -> Level 3 (C15)
   ```
   Control then returns `approved = True` to `verify_email():L1751`, which calls `self.login_user(user)` (`C2`), logging the attacker directly into the re-enabled account without credentials.

---

#### 2. Likely False Positives (FPIS) in CIS

| CIS ID | Component | Why It Is a Likely False Positive |
| :--- | :--- | :--- |
| **C6** | `AuthS3.reset_password()` & `request_reset_password()` (`modules/core/aaa/auth.py:L978–1151`) | Surfaced by Tool 2 because it reads/clears `registration_key` (`L1022, L1054, L1135`). However, both methods explicitly reject sentinel values via `if key in ("pending", "disabled", "blocked")` (`L1023`, `L1135`) and look up accounts using `reset_password_key`, not `registration_key`. Changing unverified email tokens to SHA-512 hashes leaves password reset unaffected. |
| **C11** | `AccountLockingMixin.unlock_user()` (`modules/core/aaa/lock.py:L122–146`) | Surfaced by Tool 1 because `login_user():L1183` calls `self.unlock_user(user)`. Inspection of `lock.py:L131–137` shows it updates only `{"locked": False, "failed_attempts": 0, "locked_until": None}` and never reads or writes `registration_key`. |
| **C14** | `RLP/controllers.py :: verify_email` (`L1144`) & `RLPPTM/controllers.py :: verify_email` (`L1554`) | Surfaced by Tool 2 (`verify_email` / `registration_key` matches) and Tool 3 (`RLPPTM` co-change). Both subclasses override the full verification flow via `CustomController` and **already** compute `register.keyhash(key, code)` (`RLP:L390, L1206`; `RLPPTM:L1002, L1616`), sharing only the unchanged `auth_settings.verify_email_next` redirect URL. |

---

#### 3. Likely Missing Items (Possible DIS)

Static AST and grep tracing cannot fully resolve four hidden/dynamic dependencies in Eden:
1. **Runtime resource customization hook (`modules/core/aaa/auth.py:L1730`):** `current.deployment_settings.customise_resource("auth_user")` dynamically loads template-registered callbacks by string name (`"auth_user"`). Any template callback expecting `verify_email()` to execute on a single `GET` without a form post would be invisible to AST call-graph tools.
2. **Dynamic web2py view resolution (`controllers/default.py:L1128–1143`):** `user()` assigns `response.view = "default/user.html"` as a string and probes `modules/templates/<template>/views/user.html` at runtime via `os.path.exists()`. Any template overriding `views/user.html` without a fallback `{{else:}} {{=form}}` block could break rendering of the new activation-code form.
3. **Internationalisation catalogs (`languages/*.py`):** Adding new user-facing strings — `"Confirm Registration"`, `"Missing registration key"`, `"Registration not found"`, and the updated `messages.verify_email` containing `%(code)s` — requires translation updates in `languages/*.py` that code-dependency tools never surface.
4. **Missing automated unit tests (`modules/unit_tests/core/aaa/auth.py`):** Although 7 test classes exist in `auth.py`, **0** test `register()` or `verify_email()`, so no test-file dependency is discovered automatically even though regression tests should be added.

---

#### 4. Post-Analysis Validation Against Ground-Truth Fix Commit `1b8433842` (AIS)

Comparing the pre-change estimate against the actual merged fix commit `1b8433842` (`4 files changed, 131 insertions(+), 41 deletions(-)`):

| File in Ground-Truth Commit `1b8433842` (AIS) | Diff | In Pre-Change Estimate? | Evaluation |
| :--- | :---: | :---: | :--- |
| `modules/core/aaa/auth.py` | `+118 / -30` (`148` lines) | **Yes (`SIS-1`, `SIS-2`)** | **True Positive** — modified `messages.verify_email`, `register()`, `verify_email()`, and added static `keyhash(key, code)` using `CRYPT(key=key, digest_alg="sha512", salt=None)`. |
| `controllers/default.py` | `+5 / -10` (`15` lines) | **Yes (`SIS-3`)** | **True Positive** — removed the `L1017–1025` raw-key pre-lookup and added `elif arg == "verify_email":` calling `auth.verify_email()`. |
| `views/auth/verify_email.html` | `+7 / -0` (new file) | **Yes (`C8`, Level 1)** | **True Positive (with hygiene note)** — view layer was flagged as `modify` in `C8`; however, `controllers/default.py:L1128` still sets `response.view = "default/user.html"`, leaving `views/auth/verify_email.html` with **0 references** in `git grep` across `1b8433842`. |
| `VERSION` | `+1 / -1` (`2` lines) | Excluded (release noise) | Standard Eden version bump present in 30/38 `auth.py` commits; not a code component. |

**Accuracy Summary:** **100% (3/3)** of actual modified code/view files in `1b8433842` were captured in `SIS-1`–`SIS-3` + Level-1 `C8` (zero missed Python files), **no database migration** was needed (confirming `SIS-4`), and **all 3 predicted FPIS items (`C6`, `C11`, `C14`)** were indeed untouched in the real fix.

---

### B5. Effort, risk and tool reflection

#### Effort Estimate

* **Components to modify:** **4 components across 3 files** — 3 SIS code components (`SIS-1` `AuthS3.verify_email()` + `keyhash()`, `SIS-2` `AuthS3.register()` & `__init__()` in `modules/core/aaa/auth.py`, and `SIS-3` `controllers/default.py :: user()`) plus 1 Level-1 view component (`C8`: `views/auth/verify_email.html` / `views/default/user.html`), alongside 1 DB column value-format change (`SIS-4` `auth_user.registration_key`, no schema migration required because `length=512` already fits SHA-512 output).
* **Components to retest only:** **14 CIS components** (7 at Ripple Level 1, 6 at Ripple Level 2, 1 at Ripple Level 3) — narrowing to **11 priority regression targets** once the 3 likely FPIS items (`C6`, `C11`, `C14`) are deprioritized.
* **Estimated effort:** **~1–2 developer-days** — ~0.5 day for implementation (low coding complexity because `RLP`/`RLPPTM` already provide a proven `keyhash(key, code)` reference inside the repo) plus ~0.5–1.5 days for end-to-end manual verification across templates and writing new unit tests for `register()` and `verify_email()` in `modules/unit_tests/core/aaa/auth.py`.

#### Risk Rating: `Medium`

* **Why not `High`:** The structural blast radius is tightly bounded to a single leaf authentication endpoint (`verify_email`), no database schema migration is required, and all existing `registration_key` sentinel contracts (`""`, `None`, `"disabled"`, `"pending"`, `"blocked"`) remain intact across all 24 files that read or filter the column.
* **Why not `Low`:** The change sits directly on the security-critical authentication and onboarding path, alters the user experience from one-click `GET` verification to a two-step activation-code `POST` form (invalidating any pending pre-upgrade verification emails still in user inboxes), has **0 existing unit tests** covering `register()` or `verify_email()`, and interacts with web2py's dynamic view/template customization hooks (`views/user.html`, `customise_resource("auth_user")`).

#### Tool Reflection

| Tool Used (B2) | Concrete Strength | Concrete Limitation |
| :--- | :--- | :--- |
| **Tool 1: Python `ast` Static Call-Graph & Inheritance Analyzer** | Deterministically extracted exact line-level `self.*` call chains across 3 ripple depths (`verify_email` → `s3_verify_user` → `s3_approve_user` → `s3_send_welcome_email`) and proved `AuthS3`'s exact inheritance (`AccountLockingMixin`, `gluon.tools.Auth`). | Blind to web2py runtime globals and string-based dispatch — missed the `controllers/default.py:L1121` (`form = auth()`) → `AuthS3.verify_email()` link (`0` imports of `auth.py`), dynamic `customise_resource("auth_user")` hooks, and template views. |
| **Tool 2: `git grep` Static Data-Dependency Search** | Exposed every cross-module reader/writer of `auth_user.registration_key` (97 matches across 24 files), pinpointing both the root-cause writer (`account.py:L92`) and the in-repo `keyhash()` pattern already working in `RLP`/`RLPPTM`. | Purely lexical with no control-flow or semantic filtering — produced false-positive candidates (`C6` `reset_password`, `C14` `RLP`/`RLPPTM`) that share the identifier name without being impacted by the change. |
| **Tool 3: `git log` Co-Change & `git blame` Provenance Analysis** | Uncovered non-obvious configuration/view/admin coupling (`s3cfg.py`, `controllers/admin.py`, `00_settings.py`, `views/*`) invisible to call graphs, and `git blame` revealed the 2012–2016 provenance behind the unfixed vulnerability. | High co-change noise from routine release bumps (`VERSION`, `languages/de.py`) and large bulk commits, plus broken history across file renames (`modules/s3/s3aaa.py` → `modules/core/aaa/auth.py` in Nov 2021) unless tracked explicitly. |
