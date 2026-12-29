"""Starts PaperTrace and opens it in your browser.

Run it with:   python app.py
Stop it with:  Ctrl+C
"""
import importlib.util
import json
import pathlib
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
SERVER = "http://127.0.0.1:8000/papers/demo"  # only the new server knows this address
WEBSITE = "http://localhost:5173"
FRONTEND = HERE / "frontend"
PYTHON_PACKAGES = ("fastapi", "uvicorn", "multipart", "pydantic", "dotenv", "pymupdf", "networkx", "google", "google.genai")


def in_use(port: int) -> bool:
    """A quick check, because Windows takes seconds to say that a page is not there."""
    for host in ("127.0.0.1", "::1"):
        try:
            socket.create_connection((host, port), timeout=0.2).close()
            return True
        except OSError:
            pass
    return False


def answers(url: str, words: str) -> bool:
    """True if a page is there and has these words in it, so we know it is ours."""
    if not in_use(int(url.split(":")[2].split("/")[0])):
        return False
    try:
        return words in urllib.request.urlopen(url, timeout=3).read().decode("utf-8", "ignore")
    except OSError:
        return False


def server_ready() -> bool:
    return answers(SERVER, "Attention Is All You Need")


def website_ready() -> bool:
    return answers(WEBSITE, "<title>PaperTrace</title>")


def check_python() -> None:
    if sys.version_info < (3, 10):
        sys.exit(f"This laptop has Python {sys.version.split()[0]}, and PaperTrace needs 3.10 or newer. Install it from https://python.org, then try again.")
    if not all(importlib.util.find_spec(name) for name in PYTHON_PACKAGES):
        sys.exit(f'Some Python packages are missing. Run this, then try again:\n\n  python -m pip install -r "{HERE / "backend" / "requirements.txt"}"\n')


def find_node() -> str:
    node = shutil.which("node") or shutil.which("node", path=r"C:\Program Files\nodejs")
    if not node:
        sys.exit("Node.js is missing. Install it from https://nodejs.org, open a new terminal, then try again.")
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    major, minor = (int(part) for part in version.lstrip("v").split(".")[:2])
    if (major, minor) < (22, 12):
        sys.exit(f"This laptop has Node.js {version}, and PaperTrace needs 22.12 or newer. Install it from https://nodejs.org, open a new terminal, then try again.")
    return node


def get_website_packages(node: str) -> None:
    """The first start on a laptop, or after someone added a package."""
    wanted = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    if all((FRONTEND / "node_modules" / name / "package.json").exists() for name in (*wanted["dependencies"], *wanted["devDependencies"])):
        return
    print("Getting the website packages. This is only needed once and takes about a minute...")
    npm = shutil.which("npm", path=str(pathlib.Path(node).parent)) or shutil.which("npm")
    if not npm or subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=FRONTEND).returncode != 0:
        sys.exit("The website packages could not be installed. Check your internet connection, then try again.")


def main() -> None:
    check_python()
    node = find_node()

    for port, ready in ((8000, server_ready), (5173, website_ready)):
        if in_use(port) and not ready():
            sys.exit(f"Another program is using port {port}, and PaperTrace needs it.\nClose the other terminal that is running a server, then try again.")
    if not website_ready():
        get_website_packages(node)

    print("Starting PaperTrace...")
    running, website = [], None
    try:
        if not server_ready():
            command = [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000", "--log-level", "warning"]
            running.append(subprocess.Popen(command, cwd=HERE / "backend"))
        if not website_ready():
            command = [node, "node_modules/vite/bin/vite.js", "--port", "5173", "--strictPort", "--logLevel", "warn"]
            website = subprocess.Popen(command, cwd=FRONTEND)
            running.append(website)

        for _ in range(60):
            if server_ready() and website_ready():
                break
            if website and website.poll() is not None:
                sys.exit("The website could not start. Delete the folder frontend/node_modules, then run app.py again. It gets the packages fresh.")
            if any(program.poll() is not None for program in running):
                sys.exit("PaperTrace could not start. The message above says why.")
            time.sleep(0.5)
        else:
            sys.exit("PaperTrace took too long to start. Please try again.")

        print(f"\n  PaperTrace is ready:  {WEBSITE}\n")
        webbrowser.open(WEBSITE)
        if not running:
            print("  It was already running in another window.")
            return
        print("  Keep this window open. Press Ctrl+C to stop.")
        while all(program.poll() is None for program in running):
            time.sleep(1)
        print("A part of PaperTrace stopped. Run app.py again.")
    except KeyboardInterrupt:
        print("\nPaperTrace stopped.")
    finally:
        for program in running:
            program.terminate()


if __name__ == "__main__":
    main()
