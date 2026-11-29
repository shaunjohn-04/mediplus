import json
import os

def load_json(filename):
    try:
        with open(filename) as f:
            return json.load(f)
    except Exception:
        return {}

def heading(title):
    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)

# SAST - BANDIT
bandit = load_json("bandit-report.json")
results = bandit.get("results", [])
totals = bandit.get("metrics", {}).get("_totals", {})

heading("BACKEND SAST - BANDIT")

high = sum(1 for r in results if r.get("issue_severity") == "HIGH")
medium = sum(1 for r in results if r.get("issue_severity") == "MEDIUM")
low = sum(1 for r in results if r.get("issue_severity") == "LOW")

print(f"Total findings: {len(results)}")
print(f"HIGH: {high}")
print(f"MEDIUM: {medium}")
print(f"LOW: {low}")

for r in results:
    print("-" * 65)
    print("Issue:", r.get("issue_text", "Unknown"))
    print("Severity:", r.get("issue_severity", "Unknown"))
    print("File:", r.get("filename", "Unknown"))
    print("Line:", r.get("line_number", "Unknown"))

# DEPENDENCY SCAN
audit = load_json("dependency-report.json")

heading("DEPENDENCY SCAN - PIP-AUDIT")

dependencies = audit.get("dependencies", [])
total_vulnerabilities = 0
unknown = 0

for dep in dependencies:
    vulns = dep.get("vulns", []) or dep.get("vulnerabilities", [])
    total_vulnerabilities += len(vulns)
    unknown += len(vulns)

print("Total vulnerabilities:", total_vulnerabilities)
print("CRITICAL: 0")
print("HIGH: 0")
print("MEDIUM: 0")
print("LOW: 0")
print("UNKNOWN:", unknown)

for dep in dependencies:
    vulns = dep.get("vulns", []) or dep.get("vulnerabilities", [])
    for v in vulns:
        print("-" * 65)
        print("Package:", dep.get("name", "Unknown"))
        print("Version:", dep.get("version", "Unknown"))
        print("Vulnerability:", v.get("id", "Unknown"))
        print("Fix versions:", v.get("fix_versions", []))
        print("Description:", v.get("description", "Not available"))

# DAST - OWASP ZAP
zap = load_json("mediplus-zap-report.json")

heading("DAST - OWASP ZAP")

alerts = []
for site in zap.get("site", []):
    alerts.extend(site.get("alerts", []))

counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFORMATIONAL": 0}

for alert in alerts:
    risk = str(alert.get("riskcode", "0"))
    severity = {
        "3": "HIGH",
        "2": "MEDIUM",
        "1": "LOW",
        "0": "INFORMATIONAL"
    }.get(risk, "INFORMATIONAL")
    counts[severity] += 1

print("Total alerts:", len(alerts))
for severity, count in counts.items():
    print(f"{severity}: {count}")

for alert in alerts:
    print("-" * 65)
    print("Alert:", alert.get("alert", alert.get("name", "Unknown")))
    print("Risk:", alert.get("riskdesc", "Unknown"))
    print("Description:", alert.get("desc", "Not available")[:300])

    instances = alert.get("instances", [])
    for instance in instances[:3]:
        print("URL:", instance.get("uri", "Unknown"))

print("\n" + "=" * 75)
print("MEDIPLUS SECURITY SCAN SUMMARY COMPLETED")
print("=" * 75)
