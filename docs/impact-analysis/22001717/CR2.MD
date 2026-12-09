# CR: Allow unlocking of a locked account by way of email re-verification (Issue #17)

**Name:** MUHAMMAD HAKIMI BIN MAHADZIR (22001717)
**Branch:** `assignment_hakimimahadzir`
**Analysed Commit:** `[da68c5d9a]` (fork `kimimhdzr/eden`, base branch `master`)

> *Note: Items marked `(AI)` were first suggested by an AI coding assistant (GitHub Copilot) and subsequently verified against the repository code (see B2).*

---

## A1. Describe and classify the CR

* **Change Request:** Allow a user with a locked account to unlock it via an emailed link and activation code after re-verification, rather than waiting only for an automatic lock timeout or manual administrator intervention.
* **Source:** Open GitHub Issue `#17` (*Allow unlocking of a locked account by way of email re-verification*, `sahana/eden` issue `#17`).
* **Classification & Justification:** **Perfective** (ISO/IEC 14764). Existing account locking, timeout, and admin unlock behaviour already operates as designed, so this does not fix a defect (*corrective*), adapt to an external environment change (*adaptive*), or prevent a latent failure (*preventive*). Instead, it enhances system usability and reduces administrator workload by adding a self-service email re-verification unlock option.

---

## A2. Position impact analysis in the maintenance process

Under **ISO/IEC 14764**, impact analysis takes place during the **Problem and Modification Analysis** activity (corresponding to the **Analysis** phase in **IEEE 1219**), after the modification request is identified and classified and before detailed design and implementation begin.

* **Inputs:** The classified CR (Issue #17, *perfective*), the current system source code at commit `da68c5d9a`, the `auth_user` DAL schema, and supporting artefacts (the Issue #17 discussion thread and Git commit history).
* **Decision Supported:** Whether CR7 should be approved and scheduled into an implementation sprint, which components must be modified versus retested, and how to handle technical constraints (such as `registration_key` state collision, mail server availability, and avoiding conflicts with concurrent auth changes).

---

## A3. Define the impact sets

| Impact Set | Definition (in my own words) | What it contains for CR7 |
| :--- | :--- | :--- |
| **SIS (Starting Impact Set)** | The initial set of files, classes, functions, or schema/config items I expect to change directly before full dependency tracing. | `AccountLockingMixin` (`is_user_locked`, `handle_failed_login`, `unlock_user`, lock/unlock email methods), `AuthS3` login/verification/key helpers and `auth_user` table/field definitions, `default.user` controller, auth/mailer settings, and `views/default/user.html`. |
| **CIS (Candidate Impact Set)** | The SIS plus all components potentially affected through call, data, inheritance, configuration, or co-change dependencies. | The SIS items plus `ManageUserAccount.enable_user`, mailer/config getters (`s3cfg.py`), deployment settings templates (`000_config.py`), password-reset token handling, language files, and auth unit tests. |
| **AIS (Actual Impact Set)** | The exact set of files, schema items, and tests that actually end up modified in the implementation PR. | Because Issue #17 is open and not yet implemented in this branch, the eventual implementation PR's diff (primarily locking/auth logic, controller/view/config updates if added, and auth unit tests). |
| **FPIS (False Positive Impact Set)** | Components included in the CIS that turn out not to need changes or retesting upon closer inspection. | `auth_user.locked` boolean field (declared in `auth_user`, but unused by `AccountLockingMixin` lock checks) and noisy co-change files from unrelated bulk commits. |
| **DIS (Discovered Impact Set)** | Components that do need to be changed or added but were missed during initial SIS/CIS identification. | Separate token expiry/invalidation logic, an `email_verified` state/flag if absent from schema, fallback handling when no mail server is configured, and runtime/template customization hooks (`customise_auth_user_controller`). |

---

## A4. Traceability versus dependency analysis

* **Traceability analysis** follows explicit links across different software artefacts (from requirements to design documents, source code, and test cases), requiring those artefacts and links to exist and remain up to date.
* **Dependency analysis** examines structural and runtime relationships within the codebase itself—such as function calls, inheritance, shared database fields/columns, configuration getters, and commit co-change history.

For CR7 in Sahana Eden, I mainly rely on **dependency analysis** because formal requirement and design specifications for this self-service unlock feature do not exist in the repository (only an open GitHub issue discussion). Tracing directly through Python classes, methods, DAL table definitions, settings getters, and Git history provides reliable, verifiable evidence from the codebase itself.

---

## B1. Identify the SIS

| ID | Component / Item | File Path & Line(s) | How I Found It & Expected Change |
| :--- | :--- | :--- | :--- |
| **S1** | `AccountLockingMixin` (`is_user_locked`, `handle_failed_login`, `unlock_user`, locked/unlocked email methods) | `modules/core/aaa/lock.py:32,38,55,135,179,206` | Inspected lock mixin code directly; manages lock state (`LOCKED = "failed"`, `registration_key`, `locked_until`), `unlock_user`, and lock/unlock email sending. |
| **S2** | `AuthS3` login, lock checks, `unlock_user` calls, and verification/key helpers (`register`, `verify_email`, `keyhash`, `s3_verify_user`) | `modules/core/aaa/auth.py:58,515,541,546,566,743-747,818,1166,1195,1368-1655,1746-1831,1841,2720` | Traced `AuthS3` inheritance and login/verification flows; handles lock checks, `unlock_user` calls, and existing link/code generation and validation helpers. |
| **S3** | `AuthS3.define_tables` & `auth_user` schema/fields | `modules/core/aaa/auth.py:259,287-322` (`email`: 295; `registration_key`: 310; `reset_password_key`: 313; `auth_user.locked`: 316; `failed_attempts`: 319; `locked_until`: 322) and `models/00_db.py:88,102` | Inspected `auth_user` fields and DAL table setup; evaluate if separate token/expiry/verification fields are required. |
| **S4** | Public `user` controller action | `controllers/default.py:1010,1025,1046,1054,1109,1123` | Traced public user routes (`login`, `register`, `retrieve_password`, `verify_email`) via `auth()` dispatch; add/wire unlock re-verification route/action if needed. |
| **S5** | Auth & mailer configuration wiring | `models/00_settings.py:138,174-175,191,207-213`; `modules/s3cfg.py:581,592,746,2778,2781,2784,2792` | Traced lock threshold getters (`get_auth_max_failed_logins`, `get_auth_failed_login_lock_timeout`) and mailer attachment; handle mail-disabled fallback and any new settings. |
| **S6** | User view/template | `views/default/user.html:1,5,7-11` | Checked default view rendering for user actions; update form/view if a dedicated unlock code entry screen is needed. |

![Figure B1-1: commented-out river_id and the @ToDo](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/rg_1.png)
*Figure B1-1: [Describe what your screenshot shows in `lock.py` / `auth.py`].*

---

## B2. Dependency analysis with tools

I used three read-only repository search techniques: `rg` for static symbol/reference search, `git grep` for tracked data/config references at `HEAD`, and `git log`/`git show` for history and co-change evidence. Run the following from the repository root.

### Tool 1: `rg` (ripgrep — Static Symbol & Reference Search)

```sh
rg -n 'AccountLockingMixin|is_user_locked|handle_failed_login|unlock_user|send_user_locked_email|send_user_unlocked_email|registration_key|LOCKED|verify_email|customise_auth_user_controller' modules/core/aaa/lock.py modules/core/aaa/auth.py modules/core/methods/account.py controllers/default.py
```

![Figure B1-1: RG1](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/rg_1.png)
![Figure B1-1: RG2](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/rg_2.png)
![Figure B1-1: RG3](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/rg_3.png)
*Figure B2-1: `rg` matches for the lock mixin, its callers, the registration verification flow, and the admin enable action.*

* **Finding:** The output locates `AuthS3` inheritance and explicit lock-related calls in `login_bare`, `login`, and `login_user`, plus the `default.user` `verify_email` branch and `ManageUserAccount.enable_user`'s handling of `"failed"`. This is textual reference evidence, not a complete call graph: `auth()` dispatch and template/controller customization remain runtime indirection.

### Tool 2: `git grep` (Tracked Data & Configuration Search)

```sh
git grep -n -E 'registration_key|LOCKED|"failed"|failed_attempts|locked_until|unlock_user|verify_email' HEAD -- modules/core/aaa/lock.py modules/core/aaa/auth.py modules/core/methods/account.py controllers/default.py
```

![Figure B1-2: Regis1](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_1.png)
![Figure B1-2: Regis2](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_2.png)
![Figure B1-2: Regis3](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_3.png)
![Figure B1-2: Regis4](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_4.png)
![Figure B1-2: Regis5](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_5.png)
![Figure B1-2: Regis6](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_6.png)
![Figure B1-2: Regis7](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_7.png)
![Figure B1-2: Regis8](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/regis_8.png)

```sh
git grep -n -E 'max_login_attempts|max_failed_logins|failed_login_lock_timeout|mailer|settings\.mail|get_mail_server|get_mail_sender' HEAD -- models/00_settings.py modules/s3cfg.py modules/templates/000_config.py
```

![Figure B1-3: Max1](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/max_1.png)

* **Finding:** `lock.py` defines `LOCKED = "failed"` and reads/writes `registration_key`, `failed_attempts`, and `locked_until`; `AuthS3` checks the lock during login and also uses `registration_key` for registration verification. The admin enable method accepts `"failed"` and clears lock counters. Mail is attached to auth in `models/00_settings.py`; threshold and mail options are obtained through `modules/s3cfg.py`. The config template shows `max_login_attempts` at line 86, while the getter reads `max_failed_logins` at `modules/s3cfg.py:587`, a naming discrepancy worth checking rather than assuming either key. `git grep` searches only the named tracked files at `HEAD`, and string matches can include non-call references.

### Tool 3: `git log` and `git show` (History & Co-change)

```sh
git log -12 --format='COMMIT %h %ad %s' --date=short --name-only HEAD -- modules/core/aaa/lock.py modules/core/aaa/auth.py
```

![Figure B1-3: Log1](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/log_1.png)

```sh
git show --format='COMMIT %h %ad %s' --date=short --stat --no-renames 5bbcfc5f3 4efe6b235
```

![Figure B1-4: Show1](https://github.com/kimimhdzr/eden/blob/assignment_hakimimahadzir/docs/impact-analysis/22001717/show_1.png)

* **Finding:** In the current `HEAD` history, commit `5bbcfc5f3` (“Replace locked-flag by "failed" registration key, allow re-enabling of failed accounts from Admin-UI”) changes both `modules/core/aaa/auth.py` and `modules/core/aaa/lock.py`, as well as `modules/core/methods/account.py`. Commit `4efe6b235` (“AUTH: move account locking functionality into mixin class...”) changes both auth/lock files, and also `modules/s3cfg.py` and `modules/templates/000_config.py`. These are concrete historical co-changes, not proof that every listed file must change for this CR; commit scope can add unrelated work.

### Supporting Tool: GitHub Copilot (`(AI)`)
* **Prompt used (the current request):**
  > In this repository, run read-only inspection commands (`git grep`, `git log`, or symbol search) to gather concrete evidence for B2 and B5 on Issue #17 (account lock/unlock, `registration_key`, `LOCKED` / `"failed"`, `unlock_user`, `verify_email`, and mailer/threshold config):
  > 1. Give me the exact terminal commands I should run to get clean, readable outputs for my B2 screenshots.
  > 2. Summarize what those outputs show for B2 (static call/reference search + `git grep` data/config search + `git log` history/co-change).
  > 3. Update B2 and B5 in `docs/impact-analysis/22001717/CR2.MD` with the exact tool names, commands/prompts, findings, and one strength + one limitation per tool.
* **Verification:** The symbol, data/config, and history findings above were checked against this checkout at `HEAD`. Treat Copilot as a synthesis aid, not as repository evidence; the commands and commit records above are independently reproducible.

---

## B3. Build the CIS with ripple levels

Ripple level `0` is the SIS (B1). Ripple level `1` depends directly on a SIS item, and ripple level `2` depends on a level-1 item.

| Component | Dependency Type | Ripple Level | How I Found It | Action |
| :--- | :--- | :--- | :--- | :--- |
| `AuthS3` login & lock/unlock handling (`modules/core/aaa/auth.py:515-566,541,546,743-747,818,1166-1195`) | `inheritance` / `call` | `1` | Static reference check & code trace | `modify` |
| `AuthS3.verify_email` & `s3_verify_user` (`modules/core/aaa/auth.py:1746-1831,2720-2850`) | `call` / `data` | `1` | `git grep` on `registration_key` & code trace | `modify` *(if helpers reused; else retest only)* |
| `ManageUserAccount.enable_user` (`modules/core/methods/account.py:36,101-115`) `(AI)` | `data` | `1` | `git grep` on `"failed"` / `LOCKED` & Copilot check | `retest only` |
| `models/00_settings.py:138,174-175,191,207-213` & mailer/config getters (`modules/s3cfg.py:581,592,746,2778,2781,2784,2792`) | `configuration` | `1` | Code trace of mailer & threshold getters | `retest only` *(or `modify` if new option added)* |
| `controllers/default.py` (`user` action, `1010,1025,1046,1054,1109,1123`) | `call` | `1` | Static trace of public user routes | `modify` |
| `auth_user` table / migration (`modules/core/aaa/auth.py:259,287-322`; setup `models/00_db.py:88,102`) | `data` | `1` | DAL table definition inspection | `retest only` *(or `modify` if schema added)* |
| `views/default/user.html:1,5,7-11` & `customise_auth_user_controller` (`controllers/default.py:1025,1123`) `(AI)` | `configuration` | `2` | Traced template rendering from `default.user` | `modify` *(if new view/form; else retest only)* |
| `modules/templates/000_config.py:86,88,102-110` & deployment settings | `configuration` | `2` | `git grep` on lock/mail settings | `retest only` |
| `languages/de.py:1132-1133,5397`; `languages/pl.py:1099-1100,5199` `(AI)` | `data` | `2` | `git grep` on verification/lock strings | `retest only` *(or `modify` if new strings added)* |
| `AuthS3.reset_password` & `email_reset_password` (`modules/core/aaa/auth.py:990-1069,1676-1697`) `(AI)` | `data` | `2` | Compared token/key & expiry logic in auth | `retest only` |
| `modules/unit_tests/core/aaa/auth.py:19,23,39,46,84,142,165,188,211,249,356,363,371,392,415,441,466,487,521,576` | `call` | `2` | Inspected auth unit tests for lock coverage | `modify` *(add tests & retest only)* |

### Ripple Graph
![Ripple Graph](docs/impact-analysis/<your matric number>/[VERIFY-ripple-graph.png])
*Figure B3-1: Ripple effect of CR7 from SIS (Level 0) outward to Level 1 and Level 2 components, labelled with dependency types.*

---

## B4. Check your estimate

### Hand-Trace: SIS (`AccountLockingMixin`) $\rightarrow$ Level 1 (`AuthS3` & Mailer Config) $\rightarrow$ Level 2 (`views/default/user.html` / `00_settings.py`)
1. **SIS (Level 0):** During a failed login or unlock request, `AccountLockingMixin.handle_failed_login()` (`modules/core/aaa/lock.py:55`) increments `failed_attempts` and sets `registration_key` to `LOCKED` (`"failed"`), calling `send_user_locked_email()` (`modules/core/aaa/lock.py:132,179`) or `unlock_user()` (`modules/core/aaa/lock.py:135`).
2. **Level 1:** `AuthS3` (`modules/core/aaa/auth.py:58,515-566,743-747,818,1166-1195`) inherits `AccountLockingMixin`, invokes `is_user_locked()` and `handle_failed_login()` during login, and checks `self.settings.mailer` before sending email notifications (`modules/core/aaa/lock.py:191-200`).
3. **Level 2:** `models/00_settings.py:207-213` attaches the mailer configured via `modules/s3cfg.py:2778` (`get_mail_server`), while `controllers/default.py:1123` selects `views/default/user.html:1,5,7-11`.

### Likely False Positive (FPIS)
* **`auth_user.locked` boolean field (`modules/core/aaa/auth.py:316`):** Declared on `auth_user`, so it appears directly related by name. However, inspecting `modules/core/aaa/lock.py:49-52,113-114,155-162` shows that lock state is governed by `registration_key == "failed"` (`LOCKED`) and `locked_until`, not by `auth_user.locked`. It requires neither modification nor retesting for CR7.

### Potential Missing Item (DIS)
* **Token lifecycle, `email_verified` state, and template customization hooks:**
  1. Reusing `registration_key` directly risks colliding with the `"failed"` lock sentinel (`modules/core/aaa/lock.py:32,113-114`), and `AuthS3.verify_email` validates the hashed code at `modules/core/aaa/auth.py:1816` without an explicit expiry check in that method—requiring either separate persisted fields or careful state encoding.
  2. No `email_verified` column appears in the `auth_user` field definitions (`modules/core/aaa/auth.py:287-322`; `email_verified` is a message at 166 and is set as a session confirmation at 2770), so enforcing prior email verification may require schema/approval-flag updates.
  3. Runtime hooks like `customise_auth_user_controller` (`controllers/default.py:1025`) and template overrides (`controllers/default.py:1123`) are resolved dynamically and would not appear in static symbol references.

---

## B5. Effort, risk and tool reflection

### Change Size & Effort Estimate
* **Components to modify:** **5 CIS components** have `modify` as their primary B3 action (AuthS3 login/lock handling; AuthS3 verification helpers; `controllers/default.py`; `views/default/user.html`; auth unit tests). Count is by B3 table row; conditional alternatives in parentheses are not double-counted.
* **Components to retest only:** **6 CIS components** have `retest only` as their primary B3 action (`ManageUserAccount.enable_user`; auth/mailer settings and getters; `auth_user` schema/migration; deployment config; language files; password-reset flow). Conditional alternatives in parentheses are not double-counted.
* **Estimated effort:** `[VERIFY e.g., ~80–150 LOC and 2–3 days]` including adding unit tests for lock/unlock token generation, expiry, invalidation, and mail-disabled fallback.

### Risk Rating: **Medium**
* **Reason:** Account locking and email re-verification sit on the authentication security boundary. Overloading `registration_key` (which stores both `"failed"` and registration hashes) or failing to invalidate tokens after new failed attempts could weaken brute-force protection or break account registration/admin enable flows. Furthermore, `modules/unit_tests/core/aaa/auth.py` currently lacks dedicated lock tests, so comprehensive regression tests are essential.

### Tool Reflection

| Tool | Strength | Limitation |
| :--- | :--- | :--- |
| **`rg`** — command shown in B2 | Efficiently returns line-numbered symbol/reference matches across the selected source files. | Text search does not resolve framework dispatch, dynamic hooks, or prove that a match is an executed call. |
| **`git grep`** — commands shown in B2 | Searches the tracked tree at the specified revision (`HEAD`) and exposes cross-file state/config references. | Results depend on the supplied path/pattern and can include comments or string-only matches. |
| **`git log` / `git show`** — commands shown in B2 | Identifies specific commits and files that changed together, with concise per-commit summaries/statistics. | Co-change is historical correlation, not evidence that the files are runtime dependencies; broad commits can contain unrelated edits. |
| **GitHub Copilot (`(AI)`)** — prompt shown in B2 | Helps synthesize a cross-file impact narrative from the search results. | May omit or misstate details, so every path, line, and history claim must be checked against repository output. |