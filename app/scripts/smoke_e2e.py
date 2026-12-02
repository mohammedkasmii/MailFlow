"""End-to-end smoke test of the running local stack (``docker compose up -d`` in app/). Standard library only.

Checks the fictional workflow through the web proxy (http://127.0.0.1:18080) and the Compose isolation.
Usage: python app/scripts/smoke_e2e.py   (from the repository root; never touches anything outside mailflow-dev)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BASE = "http://127.0.0.1:18080"
PROJECT = "mailflow-dev"
COMPOSE = ["docker", "compose", "-f", str(Path(__file__).resolve().parents[1] / "compose.yaml"), "-p", PROJECT]
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, info: str = "") -> None:
    results.append((name, bool(ok), info))
    print(f"[{'OK ' if ok else 'FAIL'}] {name}{(' — ' + info) if info else ''}")


def call(method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or b"null")


def docker(*args: str) -> str:
    return subprocess.run(["docker", *args], capture_output=True, text=True, check=False).stdout.strip()


def by_ext(ext: str) -> Any:
    items = call("GET", "/api/messages?view=tous")[1]["items"]
    return call("GET", f"/api/messages/{next(m['id'] for m in items if m['external_id'] == ext)}")[1]


def main() -> int:
    # 0. the analysis queue drains (retries and the permanent failure included)
    deadline, items = time.time() + 90, []
    while time.time() < deadline:
        items = call("GET", "/api/messages?view=tous")[1]["items"]
        if items and all(m["analysis_status"] != "PENDING" for m in items):
            break
        time.sleep(1)
    statuses = {m["external_id"]: m["analysis_status"] for m in items}
    check("1. all fixtures visible in « Tous les e-mails »", len(items) == 18, f"{len(items)} e-mails")
    check("   failed and invalid analyses still listed",
          statuses.get("MF-FICT-0013") == "FAILED" and statuses.get("MF-FICT-0012") == "INVALID",
          f"0012={statuses.get('MF-FICT-0012')} 0013={statuses.get('MF-FICT-0013')}")

    views = {v["id"]: v for v in call("GET", "/api/views")[1]}
    verify = {m["external_id"] for m in call("GET", "/api/messages?view=a_verifier")[1]["items"]}
    failed = by_ext("MF-FICT-0013")
    check("2. failed/invalid → « À vérifier », no automatic priority",
          {"MF-FICT-0012", "MF-FICT-0013"} <= verify and failed["priority"] is None
          and by_ext("MF-FICT-0012")["priority"] is None, f"À vérifier = {sorted(verify)}")
    urgent = {m["external_id"] for m in call("GET", "/api/messages?view=urgents")[1]["items"]}
    relances = {m["external_id"] for m in call("GET", "/api/messages?view=relances")[1]["items"]}
    check("3. multi-category counted per view, once in total",
          "MF-FICT-0004" in urgent and "MF-FICT-0004" in relances and views["tous"]["total"] == 18,
          f"urgents={views['urgents']['total']} relances={views['relances']['total']} tous={views['tous']['total']}")

    m = by_ext("MF-FICT-0001")
    runs_before = len(m["runs"])
    status, corrected = call("PATCH", f"/api/messages/{m['id']}/classification",
                             {"version": m["version"], "set": {"priority": "P1"}})
    stale, _ = call("PATCH", f"/api/messages/{m['id']}/classification", {"version": m["version"], "set": {"priority": "P3"}})
    call("POST", f"/api/messages/{m['id']}/reanalyse")
    for _ in range(30):
        again = by_ext("MF-FICT-0001")
        if again["analysis"]["pending_jobs"] == 0 and len(again["runs"]) == runs_before + 1:
            break
        time.sleep(1)
    audit = [h for h in again["history"] if h["action"] == "CORRECTION"]
    check("4. correction audited, wins over re-analysis, original kept",
          status == 200 and again["priority"] == "P1" and again["automatic"]["priority"] == "P2"
          and len(again["runs"]) == runs_before + 1 and audit and audit[0]["actor"] == "Opérateur (dev)",
          f"runs={len(again['runs'])} effective={again['priority']} auto={again['automatic']['priority']}")

    t = by_ext("MF-FICT-0007")
    triage_before = sum(h["action"] == "TRIAGE" for h in t["history"])
    s1, triaged = call("POST", f"/api/messages/{t['id']}/triage", {"version": t["version"], "state": "TRIE"})
    s2, _ = call("POST", f"/api/messages/{t['id']}/triage", {"version": t["version"], "state": "A_TRAITER"})
    s3, back = call("POST", f"/api/messages/{t['id']}/triage", {"version": triaged["version"], "state": "A_TRAITER"})
    check("5. triage reversible, audited, stale write → 409, correction stale → 409",
          (s1, s2, s3, stale) == (200, 409, 200, 409) and back["triage_state"] == "A_TRAITER"
          and sum(h["action"] == "TRIAGE" for h in back["history"]) == triage_before + 2, f"statuses={(s1, s2, s3, stale)}")

    init_out = subprocess.run([*COMPOSE, "run", "--rm", "--no-deps", "init"],
                              capture_output=True, text=True, check=False).stdout
    check("6. re-running the initialisation creates no duplicates",
          "'inserted': 0" in init_out and "'unchanged': 18" in init_out and len(call("GET", "/api/messages")[1]["items"]) == 18,
          init_out.strip().splitlines()[-1] if init_out.strip() else "no output")
    subprocess.run([*COMPOSE, "restart", "worker"], capture_output=True, check=False)
    m2 = by_ext("MF-FICT-0005")
    runs2 = len(m2["runs"])
    call("POST", f"/api/messages/{m2['id']}/reanalyse")
    for _ in range(30):
        m2b = by_ext("MF-FICT-0005")
        if m2b["analysis"]["pending_jobs"] == 0 and len(m2b["runs"]) == runs2 + 1:
            break
        time.sleep(1)
    check("   worker restart: queued job processed after restart", len(m2b["runs"]) == runs2 + 1)

    egress = subprocess.run([*COMPOSE, "exec", "-T", "worker", "python", "-c",
                             "import socket; socket.create_connection(('1.1.1.1', 443), timeout=3)"],
                            capture_output=True, text=True, check=False)
    check("7. no outbound network from api/worker (internal network)", egress.returncode != 0,
          "connection to an Internet address refused")
    check("   mock provider only", call("GET", "/api/me")[1].get("provider") == "mock")

    nets = json.loads(docker("network", "inspect", f"{PROJECT}_internal") or "[]")
    containers = json.loads(docker("inspect", *docker("ps", "-q", "--filter", f"label=com.docker.compose.project={PROJECT}").split()) or "[]")
    bindings = [b["HostIp"] for c in containers for bs in (c["HostConfig"]["PortBindings"] or {}).values() for b in bs]
    gpus = [c["Name"] for c in containers if c["HostConfig"].get("DeviceRequests")]
    others = [c["Name"] for c in containers if c["Config"]["Labels"].get("com.docker.compose.project") != PROJECT]
    check("8. isolated Compose project: internal network, 127.0.0.1 ports, no GPU",
          nets and nets[0]["Internal"] and bindings and set(bindings) == {"127.0.0.1"} and not gpus and not others,
          f"internal={nets[0]['Internal'] if nets else None} ports={sorted(set(bindings))} gpu={gpus}")

    failed_checks = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed_checks)}/{len(results)} checks passed")
    return 1 if failed_checks else 0


if __name__ == "__main__":
    sys.exit(main())
