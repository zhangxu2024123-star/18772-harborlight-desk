#!/usr/bin/env python3
"""Build a candidate workspace with Maven, boot its Spring Boot jar on a free port, run verify.py, stop it.
Usage: python3 run_workspace.py --workspace /path/to/workspace --report reports/reference.json [--skip-ui]
The candidate is never trusted: all observations are black-box HTTP/UI.
"""
import argparse, json, os, pathlib, shutil, signal, socket, subprocess, sys, time, urllib.request

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workspace", required=True); ap.add_argument("--report", required=True)
    ap.add_argument("--skip-ui", action="store_true"); ap.add_argument("--screenshots-dir", default="")
    a = ap.parse_args(); ws = pathlib.Path(a.workspace).resolve(); report = pathlib.Path(a.report).resolve(); report.parent.mkdir(parents=True, exist_ok=True)
    root = pathlib.Path(__file__).resolve().parent; here = root / "verify.py"
    # locate tools on the delivered VM or standard PATH
    env = os.environ.copy(); home = pathlib.Path.home(); extra = [str(home / ".local" / "bin"), str(home / ".local" / "toolchain" / "node-v22.24.0-linux-x64" / "bin")]
    env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    mvn = shutil.which("mvn", path=env["PATH"]); java = shutil.which("java", path=env["PATH"])
    if not mvn or not java:
        report.write_text(json.dumps({"passed": False, "error": "missing mvn/java", "mvn": mvn, "java": java}, indent=2), encoding="utf-8"); print(report.read_text()); return 2
    build_log = report.with_suffix(".build.log"); run_log = report.with_suffix(".server.log"); vlog = report.with_suffix(".verify.log")
    t0 = time.time()
    with open(build_log, "wb") as lf:
        b = subprocess.run([mvn, "-q", "-DskipTests", "package"], cwd=str(ws), env=env, stdout=lf, stderr=subprocess.STDOUT, timeout=300)
    if b.returncode != 0:
        report.write_text(json.dumps({"passed": False, "error": "maven build failed", "exit": b.returncode, "build_log": str(build_log)}, indent=2), encoding="utf-8"); print("BUILD_FAILED", build_log); print(build_log.read_text(encoding="utf-8", errors="replace")[-2000:]); return 2
    jars = sorted((ws / "target").glob("*.jar")); jars = [j for j in jars if not j.name.endswith(".original")]
    if not jars:
        report.write_text(json.dumps({"passed": False, "error": "no runnable jar in target/"}, indent=2), encoding="utf-8"); return 2
    port = free_port(); url = f"http://127.0.0.1:{port}"
    sf = open(run_log, "wb"); proc = subprocess.Popen([java, "-jar", str(jars[0]), f"--server.port={port}"], cwd=str(ws), env=env, stdout=sf, stderr=subprocess.STDOUT)
    healthy = False
    try:
        for _ in range(120):
            if proc.poll() is not None: break
            try:
                with urllib.request.urlopen(url + "/api/health", timeout=0.7) as f:
                    if f.status == 200: healthy = True; break
            except Exception: pass
            time.sleep(0.5)
        if not healthy:
            report.write_text(json.dumps({"passed": False, "error": "server did not become healthy", "server_log": str(run_log), "port": port}, indent=2), encoding="utf-8"); print("BOOT_FAILED", run_log); print(run_log.read_text(encoding="utf-8", errors="replace")[-2000:]); return 2
        cmd = [sys.executable, str(here), "--base-url", url, "--report", str(report)]
        if a.skip_ui: cmd.append("--skip-ui")
        if a.screenshots_dir: cmd += ["--screenshots-dir", str(pathlib.Path(a.screenshots_dir).resolve())]
        with open(vlog, "w", encoding="utf-8") as vf:
            v = subprocess.run(cmd, env=env, stdout=vf, stderr=subprocess.STDOUT, timeout=240)
        print(vlog.read_text(encoding="utf-8", errors="replace"))
        if report.exists():
            d = json.loads(report.read_text(encoding="utf-8")); d["workspace"] = str(ws); d["port"] = port; d["jar"] = jars[0].name; d["build_seconds"] = round(time.time() - t0, 1); d["build_log"] = str(build_log); d["server_log"] = str(run_log); report.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        return v.returncode
    finally:
        try: proc.terminate(); proc.wait(timeout=8)
        except Exception:
            try: proc.kill()
            except Exception: pass
        sf.close()

if __name__ == "__main__":
    sys.exit(main())
