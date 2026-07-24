import os
import sys
import hashlib
import urllib.parse
import requests
import color
from progress import TerminalProgressUI

REPO_OWNER = "BayLak-Egypt"
REPO_NAME = "simple-toolkit-for-termux"
BRANCH = "main"

def calculate_github_sha1(file_path):
    """Calculate SHA-1 hash matching Git's blob formatting and normalizing line endings"""
    if not os.path.exists(file_path):
        return None
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        
        content = content.replace(b'\r\n', b'\n')
        
        header = f"blob {len(content)}\0".encode('utf-8')
        return hashlib.sha1(header + content).hexdigest()
    except Exception:
        return None

def download_file(url, target_path):
    try:
        directory = os.path.dirname(target_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            
        headers = {'User-Agent': 'Toolkit-Auto-Updater'}
        response = requests.get(url, headers=headers, timeout=25)
        
        if response.status_code == 200:
            with open(target_path, 'wb') as f:
                f.write(response.content)
            return True
        else:
            return False
    except Exception:
        return False

def fetch_repo_tree():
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
                
                # استثناء مجلد library والمجلدات والملفات غير المرغوب فيها ومن ضمنها check.js
                if item_path == "library" or item_path.startswith("library/"):
                    continue
                if item_path == "check.js" or item_path.endswith("/check.js"):
                    continue
                if "__pycache__" in item_path or item_path.endswith(".pyc") or item_path.startswith(".git"):
                    continue
                    
                if item.get("type") == "blob":
                    raw_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{BRANCH}/{item_path}"
                    files_manifest[item_path] = {
                        "sha": item.get("sha"),
                        "download_url": raw_url
                    }
    except Exception:
        pass
    return files_manifest

def run():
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
            
            needs_update = False
            if not os.path.exists(target_path):
                needs_update = True
                file_status_str = "Downloading"
            elif expected_sha:
                local_sha = calculate_github_sha1(target_path)
                if local_sha != expected_sha:
                    needs_update = True
                    file_status_str = "Updating"

            if needs_update:
                ui.update(current_index, total_items, target_path, file_status_str, remaining_items)
                if download_file(url, target_path):
                    if file_status_str == "Downloading":
                        downloaded_count += 1
                    else:
                        updated_count += 1
                else:
                    file_status_str = "Failed"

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
