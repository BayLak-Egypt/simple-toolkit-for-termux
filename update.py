import os
import sys
import hashlib
import urllib.request
import urllib.parse
import urllib.error
import requests
import color
from progress import TerminalProgressUI
REPO_OWNER = "BayLak-Egypt"
REPO_NAME = "simple-toolkit-for-termux"
BRANCH = "main"
def calculate_github_sha1(file_path):
    """Calculate SHA-1 hash in the exact same way Git does"""
    if not os.path.exists(file_path):
        return None
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        header = f"blob {len(content)}\0".encode('utf-8')
        return hashlib.sha1(header + content).hexdigest()
    except Exception:
        return None
def download_file(url, target_path):
    """Download file while creating required directories and encoding space characters"""
    try:
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        safe_url = urllib.parse.quote(url, safe=':/?&=#%')
        req = urllib.request.Request(safe_url, headers={'User-Agent': 'Toolkit-Auto-Updater'})
        with urllib.request.urlopen(req, timeout=25) as response, open(target_path, 'wb') as f:
            f.write(response.read())
        return True
    except Exception as e:
        return False
def fetch_repo_tree():
    """Fetch the repository file tree from GitHub excluding the 'library' directory"""
    api_url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/git/trees/{BRANCH}?recursive=1"
    headers = {
        "User-Agent": "Toolkit-Auto-Updater",
        "Accept": "application/vnd.github.v3+json"
    }
    files_manifest = {}
    try:
        response = requests.get(api_url, headers=headers, timeout=15)
        if response.status_code == 200:
            tree_data = response.json().get("tree", [])
            for item in tree_data:
                item_path = item.get("path", "")
                if item_path == "library" or item_path.startswith("library/"):
                    continue
                if "__pycache__" in item_path or item_path.endswith(".pyc") or item_path.startswith(".git"):
                    continue
                if item.get("type") == "blob":
                    encoded_path = urllib.parse.quote(item_path)
                    raw_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{BRANCH}/{encoded_path}"
                    files_manifest[item_path] = {
                        "sha": item.get("sha"),
                        "download_url": raw_url
                    }
    except Exception:
        pass
    return files_manifest
def run():
    """Main update function with TerminalProgressUI integration"""
    ui = TerminalProgressUI(ascii_art_path="star.txt")
    try:
        ui.start()
        ui.draw_progress(0, 1, "Connecting to GitHub...", "Wait", 1)
        manifest = fetch_repo_tree()
        if not manifest:
            ui.finish(hold_time=2.0)
            print(f"{color.RED}[!] Unable to fetch update files. Please check your internet connection.{color.RESET}")
            return
        items_list = list(manifest.items())
        total_items = len(items_list)
        downloaded_count = 0
        updated_count = 0
        for i, (relative_path, file_info) in enumerate(items_list):
            current_index = i + 1
            remaining_items = total_items - current_index
            target_path = os.path.normpath(relative_path)
            expected_sha = file_info.get("sha")
            url = file_info.get("download_url")
            file_status_str = "Up-to-date"
            ui.update(current_index, total_items, target_path, "Checking", remaining_items)
            if not os.path.exists(target_path):
                file_status_str = "Downloading"
                ui.update(current_index, total_items, target_path, file_status_str, remaining_items)
                if download_file(url, target_path):
                    downloaded_count += 1
            elif expected_sha:
                local_sha = calculate_github_sha1(target_path)
                if local_sha != expected_sha:
                    file_status_str = "Updating"
                    ui.update(current_index, total_items, target_path, file_status_str, remaining_items)
                    if download_file(url, target_path):
                        updated_count += 1
            ui.complete_item(current_index, total_items, target_path, file_status_str, remaining_items)
        ui.finish(hold_time=2.0)
        print(f"\n{color.BLUE}=========================================={color.RESET}")
        if downloaded_count == 0 and updated_count == 0:
            print(f"{color.GREEN}[✓] Your current version is already up to date!{color.RESET}")
        else:
            print(f"{color.GREEN}[✓] Update completed successfully!{color.RESET}")
            print(f"{color.WHITE}- New files downloaded: {downloaded_count}{color.RESET}")
            print(f"{color.WHITE}- Files updated: {updated_count}{color.RESET}")
        print(f"{color.BLUE}=========================================={color.RESET}")
    except KeyboardInterrupt:
        ui.finish(hold_time=0.5)
        print(f"\n{color.RED}[!] Update cancelled by user.{color.RESET}")
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()
if __name__ == "__main__":
    run()
