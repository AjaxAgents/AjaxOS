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
On every request, [current_user](@ajaxos/security.py:current_user) looks the cookie up and answers "please sign
in" if it's missing or expired. Signing out ([logout](@ajaxos/api/auth.py:logout)) deletes the session.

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
before the route even starts if your role isn't high enough.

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
  is audited.
- **The role-by-tool grid**, from [permission_matrix](@ajaxos/registry.py:permission_matrix). Tools behind the CMiC
  lock carry a "company email" tag.
- **The audit trail**, from [audit_log](@ajaxos/api/admin.py:audit_log).
