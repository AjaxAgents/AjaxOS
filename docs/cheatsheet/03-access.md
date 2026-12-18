<!-- summary: sign-in, roles, project teams, the CMiC company-email lock, hidden money and the audit trail -->
<!-- tools: users -->
## Who can see what

AjaxOS has four locks, checked in this order: are you signed in, does your role allow this tool, are you on
this project's team, and (for CMiC data) are you signed in with a company email.

### Signing in

The sign-in page is [login.js](@ajaxos/static/js/views/login.js:render). It sends your email and password to
[login](@ajaxos/api/auth.py:login). Passwords are never stored as typed: [hash_password](@ajaxos/security.py:hash_password)
scrambles each one with a random "salt" using scrypt, a method designed to be slow to crack, and
[verify_password](@ajaxos/security.py:verify_password) scrambles what you type the same way and compares. If they
match, [start_session](@ajaxos/security.py:start_session) creates a [LoginSession](@ajaxos/models.py:LoginSession)
and your browser gets a cookie holding its random token. The cookie can't be read by scripts on the page.

Wrong email and wrong password get the same message, so nobody can use the form to find out who has an account.
They even take the same time: for an unknown email, [waste_a_check](@ajaxos/security.py:waste_a_check) does a full
password check against a throw-away scramble. On every request, [current_user](@ajaxos/security.py:current_user)
looks the cookie up and answers "please sign in" if it's missing or expired. Signing out
([logout](@ajaxos/api/auth.py:logout)) deletes the session.

### First sign-in: setup codes

A live site has no shared password, so new people start with **no password at all**
([verify_password](@ajaxos/security.py:verify_password) never matches an empty one). To choose one they need a
one-time **setup code**, and the rules for it live in [accounts.py](@ajaxos/services/accounts.py), each with an ID:

- **ACC-1:** an admin adds a person on Users & Permissions ([add_user](@ajaxos/api/admin.py:add_user)) and is shown a
  code like `K7QM-2XRA-9DPW` once ([new_setup_code](@ajaxos/services/accounts.py:new_setup_code)). It works once, for
  7 days. AjaxOS keeps only a scramble of it ([code_hash](@ajaxos/services/accounts.py:code_hash)), never the code.
- **ACC-2:** the very first admin of a site has nobody to give them a code. Their email is in the `AJAXOS_ADMIN_EMAILS`
  setting, which makes [ensure_admins](@ajaxos/services/accounts.py:ensure_admins) create their account at start-up,
  and they use the server's own code (`AJAXOS_SETUP_CODE`, a server secret,
  [server_code_ok](@ajaxos/services/accounts.py:server_code_ok)). It only works for a listed admin, and only once per
  code: after they've used it, that same code never works for them again. If the only admin is ever locked out, the
  operator puts a new code on the server and they use that.
- **ACC-3:** a password is at least 12 characters and isn't the email address
  ([password_problem](@ajaxos/services/accounts.py:password_problem)).
- **ACC-5:** an admin can give someone a **new code** ([new_setup_code route](@ajaxos/api/admin.py:new_setup_code)),
  e.g. when they forgot their password. That is a reset: [issue_setup_code](@ajaxos/services/accounts.py:issue_setup_code)
  removes the old password and [signs them out everywhere](@ajaxos/security.py:end_user_sessions). Admins can't
  reset themselves, so nobody locks themselves out.

On the sign-in page, "First time here? Use a setup code" switches the form to email + code + new password and sends
it to [setup](@ajaxos/api/auth.py:setup), which checks the code with
[setup_code_ok](@ajaxos/services/accounts.py:setup_code_ok), saves the password with
[finish_setup](@ajaxos/services/accounts.py:finish_setup) and signs the person straight in. The admin never learns
the password.

### Too many wrong tries

**ACC-4:** after 8 wrong passwords or setup codes for one email within 15 minutes, that email has to wait. The
counting is done by a [Throttle](@ajaxos/security.py:Throttle), like a phone that locks after too many wrong PINs.
It lives in the server's memory, which is fine because AjaxOS runs as one process.

### Roles and the tool registry

Every person has one **role**: administrator, executive, project manager, superintendent, scheduler or viewer.
The [ROLES](@ajaxos/registry.py:ROLES) list describes them.

Every tool is listed once in [the registry](@ajaxos/registry.py:TOOLS) with the level each role gets: none, read,
write or admin. [permission](@ajaxos/registry.py:permission) looks it up. The clever part is that **the menus and
the server read the same list**: the website draws its Tools menu from [tools_for](@ajaxos/registry.py:tools_for),
and the server's guard checks [user_allows](@ajaxos/registry.py:user_allows). So a menu can never show a door
the server won't open, or the other way round.

Every route is protected by a guard made by [require](@ajaxos/security.py:require), like
`Depends(require("rfis", "write"))`. The [guard](@ajaxos/security.py:require.guard) answers 403 ("not allowed")
before the route even starts if your role isn't high enough, or if the tool isn't turned on yet
([tool_status](@ajaxos/registry.py:tool_status), see [live mode](#live-mode-no-demo-data)).

### Project teams

Admins and executives see every project ([sees_all_projects](@ajaxos/security.py:sees_all_projects)). Everyone
else sees only projects whose team they're on, listed in [ProjectMember](@ajaxos/models.py:ProjectMember).
Project routes never read a project directly: they call [load_project](@ajaxos/security.py:load_project), which
answers "not found" if you're not on the team. It says "not found" rather than "forbidden" so outsiders can't
even learn the project exists.

### The CMiC company-email lock

CMiC data comes from the company's data mart, and the connection to it sees every job. So the CMiC tools
(Underbilling, CMiC Data, My CMiC Jobs) carry an extra lock in the registry: `gate="cmic"`. The lock is checked by
[gate_open](@ajaxos/registry.py:gate_open):

- If an admin set your CMiC access to **Always** or **Never**, that wins.
- Otherwise you pass only if your sign-in email ends in an approved company domain, compared exactly by
  [email_domain](@ajaxos/registry.py:email_domain). `pat@ajaxbuildingcompany.com` passes;
  `pat@ajaxbuildingcompany.com.evil.example` and `ajaxbuildingcompany.com` (no @) don't.

The lock sits on top of the role: [user_permission](@ajaxos/registry.py:user_permission) gives "none" when the
lock is shut, whatever the role says. When the role would allow it but the email doesn't, the guard says so
plainly ("CMiC data is only for people signed in with an Ajax company email"). The approved domains come from
the `AJAXOS_CMIC_EMAIL_DOMAINS` [setting](@ajaxos/config.py:Settings).

### Money is hidden from roles without Budget

Superintendents, schedulers and viewers can't open Budget, so they must never receive job-cost figures, even
inside other pages. The project cards drop money fields for them in [project_card](@ajaxos/api/projects.py:project_card),
and the status report removes them with [redact](@ajaxos/api/reports.py:redact). Any new money field must be added
to those two places.

### The audit trail

Every change is written down by [audit](@ajaxos/api/common.py:audit): who, what, which project, and what changed.
Edits copy only allowed fields with [apply_changes](@ajaxos/api/common.py:apply_changes), which also returns
exactly what changed so the note is precise. The notes are [AuditEvent](@ajaxos/models.py:AuditEvent) rows; admins
read them on the Users & Permissions page.

### Users & Permissions (admin page)

[renderUsers](@ajaxos/static/js/views/admin.js:renderUsers) shows three things:

- **Everyone who can sign in**, from [users](@ajaxos/api/admin.py:users). Admins can change a person's role or
  CMiC access (by email domain, always, or never) with [change_user](@ajaxos/api/admin.py:change_user). Each change
  is audited. **Add person** and **New code** hand out [setup codes](#first-sign-in-setup-codes); the Sign-in column
  shows who is active, who holds an unused code, and who has no password yet.
- **The role-by-tool grid**, from [permission_matrix](@ajaxos/registry.py:permission_matrix). Tools behind the CMiC
  lock carry a "company email" tag.
- **The audit trail**, from [audit_log](@ajaxos/api/admin.py:audit_log).
