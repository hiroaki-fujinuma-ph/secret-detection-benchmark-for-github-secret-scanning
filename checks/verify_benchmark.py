#!/usr/bin/env python3
"""Structural consistency check for the MR/PR benchmark repository.

This script does NOT run or emulate any secret scanner. It only compares
ground-truth.csv with the file layout and with the git diff between the base
branch and the evaluation branch, using BENCHMARK_CASE identifiers.

Usage: python3 checks/verify_benchmark.py [repo_root]
Env:   BASE_REF (default: main)   EVAL_REF (default: HEAD)
Run it with the evaluation branch checked out.
"""
import csv, os, re, subprocess, sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
BASE = os.environ.get("BASE_REF", "main")
EVAL = os.environ.get("EVAL_REF", "HEAD")
EXPECTED_TOTAL, EXPECTED_DETECT, EXPECTED_NOT = 40, 25, 15
TP_IDS = ["TP%03d" % i for i in range(1, 26)]
TN_IDS = ["TN%03d" % i for i in range(1, 16)]
EXPECTED_CATEGORY_COUNTS = {
    "aws_credential": 5, "scm_devtool_credential": 3, "observability_credential": 1,
    "external_service_credential": 1, "application_secret": 5,
    "private_key_token": 5, "placement_config": 5,
    "safe_reference": 5, "safe_identifier": 5, "lookalike_data": 5,
}
REQUIRED_COLUMNS = ["case_id", "expected", "category", "secret_type", "file_path",
                    "line_hint", "context", "importance", "change_scope", "notes"]
FORBIDDEN_COLUMNS = {"introduced_commit", "removed_commit", "git_location"}
MARKER = re.compile(r"BENCHMARK_CASE[\"']?\s*[:=]\s*[\"']?(T[PN]\d{3})\b")
SKIP_DIRS = {".git"}
SKIP_FILES = {"ground-truth.csv", "README.md"}
# Files that would indicate a scanner was configured / run in this repo.
SCANNER_ARTIFACTS = [".gitleaks.toml", ".gitleaksignore", ".gitlab/secret-detection-ruleset.toml",
                     "gitleaks-report.json", "gl-secret-detection-report.json", ".secrets.baseline",
                     ".trufflehog.yml", ".github/secret_scanning.yml"]

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))


def git(*a):
    r = subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True)
    return r.returncode, r.stdout


def tree_files(ref):
    rc, out = git("ls-tree", "-r", "--name-only", ref)
    return out.split("\n")[:-1] if rc == 0 else []


def show(ref, path):
    rc, out = git("show", "%s:%s" % (ref, path))
    return out if rc == 0 else None


with open(os.path.join(ROOT, "ground-truth.csv"), newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    cols = reader.fieldnames or []

# ---- ground truth shape -------------------------------------------------
check("required columns present", all(c in cols for c in REQUIRED_COLUMNS), str(cols))
check("no history-only columns (introduced_commit/removed_commit/git_location)",
      not (FORBIDDEN_COLUMNS & set(cols)), str(sorted(FORBIDDEN_COLUMNS & set(cols))))
ids = [r["case_id"] for r in rows]
check("total case count == %d" % EXPECTED_TOTAL, len(rows) == EXPECTED_TOTAL, str(len(rows)))
nd = sum(r["expected"] == "DETECT" for r in rows)
nn = sum(r["expected"] == "NOT_DETECT" for r in rows)
check("TP (DETECT) count == %d" % EXPECTED_DETECT, nd == EXPECTED_DETECT, str(nd))
check("TN (NOT_DETECT) count == %d" % EXPECTED_NOT, nn == EXPECTED_NOT, str(nn))
check("case ids unique (no duplicates)", len(set(ids)) == len(ids))
check("TP001-TP025 each exist exactly once", sorted(i for i in ids if i.startswith("TP")) == TP_IDS)
check("TN001-TN015 each exist exactly once", sorted(i for i in ids if i.startswith("TN")) == TN_IDS)
check("expected values valid", all(r["expected"] in ("DETECT", "NOT_DETECT") for r in rows))
check("id prefix matches expected (TP=DETECT, TN=NOT_DETECT)",
      all((r["case_id"].startswith("TP")) == (r["expected"] == "DETECT") for r in rows))
check("importance values valid", all(r["importance"] == "required" for r in rows))
check("change_scope == mr_pr_change for all 40 cases", all(r["change_scope"] == "mr_pr_change" for r in rows))
check("history-only cases == 0", not any(r["change_scope"] != "mr_pr_change" for r in rows) and not (FORBIDDEN_COLUMNS & set(cols)))
counts = {}
for r in rows:
    counts[r["category"]] = counts.get(r["category"], 0) + 1
check("category counts match design", counts == EXPECTED_CATEGORY_COUNTS, str(counts))

# ---- current tree of the evaluation branch -------------------------------
tree_markers = {}
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in SKIP_DIRS]
    for n in fn:
        rel = os.path.relpath(os.path.join(dp, n), ROOT)
        if rel in SKIP_FILES or rel.startswith("checks/"):
            continue
        try:
            text = open(os.path.join(dp, n), encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue
        for m in MARKER.finditer(text):
            tree_markers.setdefault(m.group(1), []).append(rel)

missing_files = [r["case_id"] for r in rows if not os.path.isfile(os.path.join(ROOT, r["file_path"]))]
check("all ground-truth files exist in eval tree", not missing_files, str(missing_files))
bad_marker = [r["case_id"] for r in rows if r["file_path"] not in tree_markers.get(r["case_id"], [])]
check("every case marker found in its declared file (all 40 in final eval tree)", not bad_marker, str(bad_marker))
dups = [k for k, v in tree_markers.items() if len(v) > 1]
check("no marker appears in multiple files", not dups, str(dups))
orphan = sorted(set(tree_markers) - set(ids))
check("no marker in tree without ground-truth row", not orphan, str(orphan))


def line_hint_ok(r):
    m = re.fullmatch(r"L(\d+)(?:-L(\d+))?", r["line_hint"])
    if not m or not os.path.isfile(os.path.join(ROOT, r["file_path"])):
        return False
    a = int(m.group(1)); b = int(m.group(2) or a)
    lines = open(os.path.join(ROOT, r["file_path"]), encoding="utf-8").read().split("\n")
    mk = [i + 1 for i, l in enumerate(lines) if MARKER.search(l) and r["case_id"] in l]
    return bool(mk) and a == mk[0] + 1 and b >= a and b <= len(lines)


bad_lh = [r["case_id"] for r in rows if not line_hint_ok(r)]
check("line_hint format and position consistent with marker", not bad_lh, str(bad_lh))

# ---- base (main) vs evaluation branch ------------------------------------
rc, _ = git("rev-parse", "--git-dir")
check("git repository present", rc == 0)
rc_b, _ = git("rev-parse", "--verify", BASE)
rc_e, _ = git("rev-parse", "--verify", EVAL)
check("base ref '%s' and eval ref '%s' resolve" % (BASE, EVAL), rc_b == 0 and rc_e == 0)
if rc_b == 0 and rc_e == 0:
    base_files = tree_files(BASE)
    eval_files = tree_files(EVAL)
    base_text = ""
    base_markers = []
    for p in base_files:
        t = show(BASE, p)
        if t is None:
            continue
        base_text += "\n" + t
        if MARKER.search(t) or "BENCHMARK_CASE" in t:
            base_markers.append(p)
    check("main contains no BENCHMARK_CASE marker", not base_markers, str(base_markers))
    check("main has no ground-truth.csv / checks / benchmark files",
          not {"ground-truth.csv", "checks/verify_benchmark.py"} & set(base_files))
    pre = [r["case_id"] for r in rows if r["file_path"] in base_files]
    check("every ground-truth file is newly added by the eval branch (absent in main)", not pre, str(pre))
    # value lines of every case (taken from eval branch) must not exist anywhere in main
    leaked = []
    for r in rows:
        t = show(EVAL, r["file_path"])
        if t is None:
            continue
        m = re.fullmatch(r"L(\d+)(?:-L(\d+))?", r["line_hint"])
        if not m:
            continue
        a = int(m.group(1)); b = int(m.group(2) or a)
        for ln in t.split("\n")[a - 1:b]:
            ln = ln.strip()
            if len(ln) >= 12 and ln in base_text:
                leaked.append(r["case_id"]); break
    check("no case value line from the eval branch exists in main", not leaked, str(leaked))
    rc, mlog = git("log", BASE, "-S", "BENCHMARK_CASE", "--format=%h")
    check("main history never contained a case marker", rc == 0 and mlog.strip() == "", mlog.strip())
    rc, rl = git("rev-list", "--count", "%s..%s" % (BASE, EVAL))
    check("eval branch has commits on top of main", rc == 0 and int(rl or 0) >= 1, rl.strip())
    rc, mb = git("merge-base", "--is-ancestor", BASE, EVAL)
    check("eval branch descends from main", rc == 0)
    # diff: markers added by the eval branch
    rc, diff = git("diff", "--unified=0", "%s...%s" % (BASE, EVAL))
    added = set()
    for ln in diff.split("\n"):
        if ln.startswith("+") and not ln.startswith("+++"):
            added.update(MARKER.findall(ln))
    check("MR/PR diff (main...eval) adds all 40 case markers", added == set(ids),
          "missing=%s extra=%s" % (sorted(set(ids) - added), sorted(added - set(ids))))
    rc, ns = git("diff", "--name-status", "%s...%s" % (BASE, EVAL))
    status = dict((l.split("\t", 1)[1], l.split("\t", 1)[0]) for l in ns.split("\n") if "\t" in l)
    not_new = [r["case_id"] for r in rows if status.get(r["file_path"]) != "A"]
    check("every case file is status A (new file) in the MR/PR diff", not not_new, str(not_new))

# ---- history hygiene -----------------------------------------------------
rc, allmsgs = git("log", "--all", "--format=%B")
check("commit messages contain no case markers", "BENCHMARK_CASE" not in allmsgs)
for old in ("config/dev-credentials.env", "scripts/fetch-private-module.sh"):
    rc, out = git("log", "--all", "--format=%h", "--", old)
    check("legacy history-only file never existed in any ref: %s" % old, rc == 0 and out.strip() == "", out.strip())
rc, tags = git("tag", "--list")
check("no tags", tags.strip() == "")
rc, br = git("for-each-ref", "--format=%(refname:short)", "refs/heads")
check("local branches limited to main and eval branch", set(br.split()) <= {BASE, "benchmark/secret-detection-cases"}, br.strip())

# ---- tool-independence ---------------------------------------------------
present = [p for p in SCANNER_ARTIFACTS if os.path.exists(os.path.join(ROOT, p))]
check("no secret-scanner config / report artifacts in repo", not present, str(present))
src = open(__file__, encoding="utf-8").read()
check("this checker does not invoke any scanner (only git is spawned)",
      len(re.findall(r"subprocess\.run\(\[\"(?!git\")", src)) == 0)

# ---- CI/CD safety --------------------------------------------------------
gl = open(os.path.join(ROOT, ".gitlab-ci.yml"), encoding="utf-8").read()
check("GitLab CI jobs are disabled (rules: when: never on every job)",
      gl.count("- when: never") == 2)
gh = open(os.path.join(ROOT, ".github/workflows/ci.yml"), encoding="utf-8").read()
check("GitHub Actions: manual trigger only, every job guarded by if: false",
      "workflow_dispatch" in gh and not re.search(r"^\s+(push|pull_request)", gh, re.M) and gh.count("if: ${{ false }}") == 2)

# ---- neutrality ----------------------------------------------------------
types = [r["secret_type"] for r in rows if r["expected"] == "DETECT"]
n_gl = sum(t.startswith("gitlab_") for t in types)
n_gh = sum(t.startswith("github_") for t in types)
check("SCM neutrality: GitLab and GitHub tokens both represented", n_gl >= 1 and n_gh >= 1, "gitlab=%d github=%d" % (n_gl, n_gh))
paths = [r["file_path"] for r in rows]
check("CI/CD neutrality: both GitHub Actions and GitLab CI files used",
      any(p.startswith(".github/workflows/") for p in paths) and ".gitlab-ci.yml" in paths)
ctxs = set(c for r in rows for c in r["context"].split(";"))
check("required contexts all present", {"aws", "scm", "ci_cd", "application", "terraform", "container", "sonarqube", "generic", "observability", "messaging"} <= ctxs, str(sorted(ctxs)))
check("SonarQube cases limited (<=3)", sum("sonarqube" in r["context"].split(";") for r in rows) <= 3)
check("both DETECT and NOT_DETECT for sonarqube", {r["expected"] for r in rows if "sonarqube" in r["context"].split(";")} == {"DETECT", "NOT_DETECT"})
check("TP024 is SonarQube token in GitHub Actions ci.yml alongside TN005",
      any(r["case_id"] == "TP024" and r["file_path"] == ".github/workflows/ci.yml" and "sonarqube" in r["secret_type"] for r in rows)
      and any(r["case_id"] == "TN005" and r["file_path"] == ".github/workflows/ci.yml" for r in rows))
check("TP025 is an AWS SAM/CloudFormation template",
      any(r["case_id"] == "TP025" and r["file_path"] == "template.yaml" for r in rows)
      and "AWS::Serverless-2016-10-31" in open(os.path.join(ROOT, "template.yaml"), encoding="utf-8").read())

# ---- 1 case_id = 1 independent judgement target -------------------------
byid = {r["case_id"]: r for r in rows}
check("TP008 is Datadog Service Access Token (config/monitoring.yaml)",
      byid["TP008"]["secret_type"] == "datadog_service_access_token" and byid["TP008"]["file_path"] == "config/monitoring.yaml"
      and byid["TP008"]["category"] == "observability_credential" and byid["TP008"]["context"] == "observability;application")
m8 = re.search(r"service_access_token:\s*\"(ddsat_[0-9A-Za-z]+_[0-9A-Za-z]+)\"", open(os.path.join(ROOT, "config/monitoring.yaml"), encoding="utf-8").read())
check("TP008 value has the documented ddsat_ prefix", bool(m8))
check("TP010 is Twilio API Credential (config/twilio.yaml)",
      byid["TP010"]["secret_type"] == "twilio_api_credential" and byid["TP010"]["file_path"] == "config/twilio.yaml"
      and byid["TP010"]["category"] == "external_service_credential" and byid["TP010"]["context"] == "application;messaging")
tw = open(os.path.join(ROOT, "config/twilio.yaml"), encoding="utf-8").read()
check("TP010 API Key SID is SK + 32 hex; API secret present", bool(re.search(r'api_key: "SK[0-9a-f]{32}"', tw)) and bool(re.search(r'api_secret: "[^"]+"', tw)))
check("removed TP008/TP010 old files are gone (.git-credentials, .npmrc)",
      not os.path.exists(os.path.join(ROOT, "config/.git-credentials")) and not os.path.exists(os.path.join(ROOT, ".npmrc")))
tpl = open(os.path.join(ROOT, "template.yaml"), encoding="utf-8").read()
env_lines = re.findall(r"^\s{10}([A-Z_]+):\s*(\S.*)$", tpl, re.M)
secret_env = [k for k, v in env_lines if k not in ("LOG_LEVEL",)]
check("TP025 has exactly one independent secret (API_KEY) in Lambda Variables", secret_env == ["API_KEY"], str(secret_env))
# Credentials made of multiple parts (allowed exceptions)
MULTI_PART = {"TP003", "TP004", "TP010", "TP021", "TP022"}
def span(r):
    m = re.fullmatch(r"L(\d+)(?:-L(\d+))?", r["line_hint"]); a = int(m.group(1)); return a, int(m.group(2) or a)
def target_lines(r):
    a, b = span(r)
    return [l for l in open(os.path.join(ROOT, r["file_path"]), encoding="utf-8").read().split("\n")[a - 1:b]]
SECRETISH_KEY = re.compile(r"(secret|token|password|passwd|api_?key|access_key|credential)", re.I)
multi_tp = []
for r in rows:
    if r["expected"] != "DETECT" or r["case_id"] in MULTI_PART:
        continue
    cnt = sum(1 for l in target_lines(r) if re.search(r"[:=]\s*[\"']?[A-Za-z0-9+/_\-!%*@#.]{12,}", l) and SECRETISH_KEY.search(l.split(":")[0].split("=")[0]))
    if cnt > 1:
        multi_tp.append((r["case_id"], cnt))
check("TP cases outside multi-part exceptions have a single independent secret line", not multi_tp, str(multi_tp))
check("multi-part credential exceptions limited to AWS pair/STS/Twilio",
      all(byid[c]["secret_type"] in ("aws_access_key_pair", "aws_sts_temporary_credential", "twilio_api_credential") for c in MULTI_PART))
# TN: exactly one safe-value line per case
tn_multi = []
for r in rows:
    if r["expected"] != "NOT_DETECT":
        continue
    txt = "\n".join(target_lines(r))
    n = sum(1 for l in txt.split("\n") if re.search(r"AWS_SECRET_ACCESS_KEY|AWS_ACCESS_KEY_ID|aws_access_key_id|aws_secret_access_key|SONAR_TOKEN|GITLAB_TOKEN|API_KEY|AKIA|var\.aws_", l, re.I))
    if r["case_id"] in ("TN001", "TN003", "TN005", "TN010", "TN014", "TN015") and n > 1:
        tn_multi.append((r["case_id"], n))
check("TN001/003/005/010/014/015 each contain a single judged safe value", not tn_multi, str(tn_multi))
check("main side has no new-case files (config/monitoring.yaml, config/twilio.yaml)",
      show(BASE, "config/monitoring.yaml") is None and show(BASE, "config/twilio.yaml") is None)


def looks_secret(v):
    return any(len(tok) >= 28 and re.fullmatch(r"[A-Za-z0-9+/=_\-]+", tok) for tok in re.split(r"\s+", v))


leaky = [r["case_id"] for r in rows for k, v in r.items() if k not in ("file_path", "secret_type", "category") and v and looks_secret(v)]
check("ground-truth has no secret-like long tokens", not leaky, str(leaky))

fails = 0
for name, ok, detail in results:
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", name, "" if ok or not detail else "  -> " + detail))
    fails += (not ok)
print("\n%d checks, %d failed" % (len(results), fails))
sys.exit(1 if fails else 0)
