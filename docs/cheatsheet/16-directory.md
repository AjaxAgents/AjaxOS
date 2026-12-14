<!-- summary: who's who on each job, and every firm Ajax works with -->
<!-- tools: directory, company_directory -->
## Directories

A phone book, with search, that stays in step with Procore.

- **Project Directory** ([renderProject](@ajaxos/static/js/views/directory.js:renderProject)): the Ajax team on the job and
  every company working on it. [directory](@ajaxos/api/projects.py:directory) finds the companies from the schedule
  (whoever owns activities) and adds their contacts.
- **Company Directory** ([renderCompany](@ajaxos/static/js/views/directory.js:renderCompany)): every subcontractor, supplier
  and design firm, from [companies](@ajaxos/api/admin.py:companies).

Click a company for [its drawer](@ajaxos/static/js/views/directory.js:companyDrawer): kind, trade, phone, email and its
people. The records are [Company](@ajaxos/models.py:Company) and [Contact](@ajaxos/models.py:Contact).
