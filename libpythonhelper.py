import subprocess
import sys
import os
import time
import threading
HISTORY_FILE = ".installed_cache"
GREEN = "\033[92m"
RESET = "\033[0m"
SPINNERS = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
class Spinner:
    def __init__(self, message=""):
        self.message = message
        self.stop_running = False
        self.thread = None
    def _spin(self):
        idx = 0
        while not self.stop_running:
            sys.stdout.write(f"\r{GREEN}{SPINNERS[idx]}{RESET} {self.message}")
            sys.stdout.flush()
            idx = (idx + 1) % len(SPINNERS)
            time.sleep(0.1)
    def start(self):
        self.stop_running = False
        self.thread = threading.Thread(target=self._spin)
        self.thread.start()
    def stop(self, final_msg="Ready"):
        self.stop_running = True
        if self.thread:
            self.thread.join()
        sys.stdout.write(f"\r\033[K{GREEN}✔{RESET} {self.message} ... {final_msg}\n")
        sys.stdout.flush()
def load_cache():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return set(line.strip() for line in f if line.strip())
    return set()
def save_cache(pkg_name):
    with open(HISTORY_FILE, "a") as f:
        f.write(f"{pkg_name}\n")
def extract_package_name(package):
    return package.split('>=')[0].split('==')[0].split('>')[0].split('<')[0].split(';')[0].strip().lower()
def install(package_name):
    installed_set = load_cache()
    pkg_name = extract_package_name(package_name)
    try:
        __import__(pkg_name.replace("-", "_"))
        print(f"{GREEN}✔{RESET} {pkg_name} ... Ready (Already Installed)")
        if pkg_name not in installed_set:
            save_cache(pkg_name)
        return True
    except ImportError:
        pass
    if pkg_name in installed_set:
        print(f"{GREEN}✔{RESET} {pkg_name} ... Ready (Cached)")
        return True
    spinner = Spinner(pkg_name)
    spinner.start()
    success = False
    try:
        res = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--prefer-binary", "--no-build-isolation", package_name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30
        )
        if res.returncode == 0:
            success = True
    except:
        pass
    if not success:
        try:
            res = subprocess.run(
                [sys.executable, "-m", "pip", "install", package_name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20
            )
            if res.returncode == 0:
                success = True
        except:
            pass
    if success:
        spinner.stop("Ready")
        save_cache(pkg_name)
        return True
    else:
        spinner.stop_running = True
        if spinner.thread:
            spinner.thread.join()
        sys.stdout.write(f"\r\033[K{GREEN}✘{RESET} {pkg_name} ... Not supported in Termux\n")
        sys.stdout.flush()
        return False
