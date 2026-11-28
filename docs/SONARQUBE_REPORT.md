# SE3002 Software Quality Engineering – SonarCloud Static Analysis Report

**System Under Test:** Frappe CRM (`crm_deal`, `crm_lead`)  
**Document Reference:** `docs/SONARQUBE_REPORT.md`

---

## 1. SonarCloud CI Configuration

- Configuration file: [`sonar-project.properties`](../sonar-project.properties)
  - `sonar.projectKey=i243137-oss_frappe-crm-sqe`
  - `sonar.organization=i243137-oss`
  - `sonar.sources=crm/crm/fcrm/doctype/crm_deal,crm/crm/fcrm/doctype/crm_lead`
  - `sonar.tests=tests/team`
  - `sonar.python.coverage.reportPaths=coverage.xml`
  - `sonar.qualitygate.wait=true`
- CI Workflow: [`.github/workflows/sqe_quality_gate.yml`](../.github/workflows/sqe_quality_gate.yml) runs `SonarSource/sonarcloud-github-action@master` and exports the quality gate status JSON to `docs/sonar/sonarcloud_quality_gate.json`.

---

## 2. Setup Prerequisite

To activate live SonarCloud scanning in GitHub Actions, the repository owner must add `SONAR_TOKEN` as a GitHub Actions repository secret (from SonarCloud -> My Account -> Security). Once `SONAR_TOKEN` is set and the workflow runs, `docs/sonar/sonarcloud_quality_gate.json` is uploaded as a CI artifact.
