"""CoalByte generic Python egg entry point (no Docker or root required)."""
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def main():
    if sys.platform!="linux" or platform.machine()!="x86_64" or sys.implementation.name!="cpython":
        raise SystemExit("CoalByte profile requires Linux x86_64 CPython.")
    version=f"{sys.version_info.major}{sys.version_info.minor}"
    lock=ROOT/"locks"/f"coalbyte-linux-x86_64-py{version}.txt"
    if not lock.is_file():
        raise SystemExit(f"No verified lock for Python {sys.version_info.major}.{sys.version_info.minor}; choose supported runtime.")
    print(f"TransitFlow Cloud Lite: Python {sys.version_info.major}.{sys.version_info.minor}",flush=True)
    envdir=ROOT/".venv"
    python=envdir/"bin"/"python"
    marker=envdir/".transitflow-lock"
    digest=hashlib.sha256(lock.read_bytes()).hexdigest()
    if not python.is_file() or not marker.is_file() or marker.read_text().strip()!=digest:
        # Avoid passing provider credentials to dependency installation subprocesses.
        clean={k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL","TMPDIR","SSL_CERT_FILE","SSL_CERT_DIR"}}
        subprocess.run([sys.executable,"-m","venv","--clear",str(envdir)],check=True,env=clean)
        subprocess.run([str(python),"-m","pip","--isolated","install","--index-url","https://pypi.org/simple","--require-hashes","--only-binary=:all:","-r",str(lock)],check=True,env=clean)
        subprocess.run([str(python),"-m","pip","check"],check=True,env=clean)
        marker.write_text(digest+"\n")
    env=os.environ.copy()
    env["PYTHONPATH"]=str(ROOT/"src")
    env["PYTHONUNBUFFERED"]="1"
    env.setdefault("PORT","27086")
    os.chdir(ROOT)
    os.execve(str(python),[str(python),"-m","transitflow.cloud_lite"],env)

if __name__=="__main__":
    main()
