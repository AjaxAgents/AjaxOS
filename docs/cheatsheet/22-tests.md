<!-- summary: the automatic checks, the build pipeline, and how changes are shipped -->
## Tests, scripts and shipping

### Tests

Every change runs the automatic tests (`python -m pytest`). They run offline against a throw-away demo database
([conftest.py](@tests/conftest.py)), and each business rule has at least one. A few worth knowing:

- [test_api.py](@tests/test_api.py): sign-in is required, the safety header is required, every live tool answers, a viewer
  can't change anything or see money, and the full life of an RFI.
- [test_cmic_access.py](@tests/test_cmic_access.py): the company-email lock, including look-alike domains, admin
  overrides, menus and routes agreeing, and private reports.
- [test_bigquery.py](@tests/test_bigquery.py): every read-only lock, and that only the five read methods ever touch the client.
- [test_underbilling_report.py](@tests/test_underbilling_report.py): the BGI rules give BGI's answers on BGI's own example.
- [test_cpm.py](@tests/test_cpm.py) and [test_rules.py](@tests/test_rules.py): the schedule maths and the delivery rules.
- [test_cheatsheet.py](@tests/test_cheatsheet.py): this CheatSheet is complete and up to date.

### Shipping a change

Work happens on a branch, then a pull request, then the tests must pass, then it's merged. The
[CI workflow](@.github/workflows/ci.yml) runs the tests on GitHub for every pull request. IT deploys the server as a container
from the [Dockerfile](@Dockerfile) (see [DEPLOY.md](@docs/DEPLOY.md)).

### The demo site on Azure

The [deploy workflow](@.github/workflows/azure.yml) runs after every change to main: it runs the tests, packs AjaxOS into a
container image (the same [Dockerfile](@Dockerfile) IT would use) and, once Azure is connected, puts it live on Azure
Container Apps with [provision.sh](@deploy/azure/provision.sh). The first time, that script builds everything the app needs:
a storage share for the database, the Container Apps environment and the app itself from
[containerapp.yaml](@deploy/azure/containerapp.yaml). After that it only swaps in the new image.

GitHub signs in to Azure as a "robot" identity made once by [setup-access.sh](@deploy/azure/setup-access.sh). There is no
password: GitHub proves the request comes from the main branch of this repository, and the robot may only touch the AjaxOS
resource group. The database is a file on a network share, which can't do the fast "write-ahead" journal, so the app is told to
use the plain one through the [sqlite_journal setting](@ajaxos/config.py:_journal_mode). The step-by-step guide is in
[DEPLOY.md](@docs/DEPLOY.md).

Two more one-time scripts, run in Azure Cloud Shell:

- [go-live.sh](@deploy/azure/go-live.sh) switches the site to [live mode](#live-mode-no-demo-data): demo mode off, a
  fresh database file, the given emails as administrators, and a one-time setup code stored only as an Azure secret.
- [spend-cap.sh](@deploy/azure/spend-cap.sh) keeps the monthly bill under a limit. Azure budgets only send emails, so
  it adds an off switch: at 80% of the budget a small Logic App stops the app (a stopped app costs nothing), and
  another starts it again on the 1st of the month. While the app is stopped, provision.sh skips deploying rather than
  waking it up.

### Helper scripts

- [build_preview.py](@scripts/build_preview.py:build) builds the [browser preview](#the-browser-preview).
- [cheatsheet.py](@scripts/cheatsheet.py:main) builds [this CheatSheet](#this-cheatsheet).
- [vendor_icons.py](@scripts/vendor_icons.py:main) copies the icons AjaxOS uses into the website.
- [bigquery_schema.py](@scripts/bigquery_schema.py:main) lists BigQuery table and column names for the CMiC field map.
