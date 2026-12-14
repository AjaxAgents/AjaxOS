<!-- summary: the made-up projects, people and CMiC months that fill an empty AjaxOS -->
## Demo data

The repository is public, so it never holds real project data. Instead an empty AjaxOS fills itself with made-up but
realistic data, so every page has something to show and every rule has something to check.

- [seed_demo](@ajaxos/services/seed.py:seed_demo) creates demo people (one per role, all with the same demo password),
  companies, building departments and five fictional projects from [PROJECTS](@ajaxos/services/seed.py:PROJECTS).
- [_seed_project](@ajaxos/services/seed.py:_seed_project) builds each project completely: a schedule from a
  [template](@ajaxos/services/seed.py:schedule_template) with real critical-path dates, submittals, RFIs, daily logs,
  deliveries, inspections, budget, change orders and billing months, all consistent with each other.
- [demo_cmic.build](@ajaxos/services/demo_cmic.py:build) makes three months of fictional CMiC exports covering the demo
  projects plus made-up jobs, with a few planted errors (E1, E6, P1, P2) so the data checks have something to catch.
- [ensure_demo_guest](@ajaxos/services/seed.py:ensure_demo_guest) adds an owner's representative from outside the company,
  so you can see the [company-email lock](#the-cmic-company-email-lock) keep them out of CMiC data.

Everything uses a fixed random seed, so the demo is the same every time. The sign-in page lists one demo account per role
([demo_accounts](@ajaxos/api/auth.py:demo_accounts)) when demo mode is on. Delete `data/ajaxos.db` to start fresh.
