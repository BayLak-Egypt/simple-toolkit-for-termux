import os
import sys
import hashlib
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
import color
from progress import TerminalProgressUI
def calculate_github_sha1(file_path):
    if not os.path.exists(file_path):
        return None
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        header = f"blob {len(content)}\0".encode('utf-8')
        return hashlib.sha1(header + content).hexdigest()
    except Exception:
        return None
def download_file_silent(url, target_path):
    try:
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        req = urllib.request.Request(url, headers={'User-Agent': 'Library-Checker-App'})
        with urllib.request.urlopen(req, timeout=15) as response, open(target_path, 'wb') as f:
            f.write(response.read())
        return True
    except Exception:
        return False
def run():
    ui = TerminalProgressUI(ascii_art_path="star.txt")
    try:
        ui.start()
        ui.draw_progress(0, 2, "Checking & Installing Python Libraries...", "Init", 2)
        try:
            import download_library
            for method in ['install_missing_libraries', 'download_all', 'main', 'install', 'check', 'run']:
                if hasattr(download_library, method) and callable(getattr(download_library, method)):
                    getattr(download_library, method)()
                    break
        except Exception:
            pass
        ui.draw_progress(1, 2, "Fetching Manifest from GitHub Server...", "Fetching", 1)
        manifest = {}
        try:
            import core_links
            if hasattr(core_links, 'get_combined_manifest'):
                manifest = core_links.get_combined_manifest()
        except Exception:
            pass
        if not manifest:
            ui.finish(hold_time=2.0)
            print(f"{color.RED}[!] MANIFEST IS EMPTY! Check if 'libraryLinks.js' or 'plugins/github_server.py' exists.{color.RESET}")
            return
        items_list = list(manifest.items())
        total_items = len(items_list)
        downloaded_count = 0
        updated_count = 0
        def process_single_file(index, filename, file_info):
            target_path = os.path.join("library", filename)
            url = file_info.get("download_url") or file_info.get("url", "")
            expected_sha = file_info.get("hash") or file_info.get("sha")
            status = "Up-to-date"
            action_taken = None
            if not os.path.exists(target_path):
                status = "Downloading"
                if url and download_file_silent(url, target_path):
                    action_taken = 'downloaded'
            elif expected_sha:
                local_sha = calculate_github_sha1(target_path)
                if local_sha != expected_sha:
                    status = "Updating"
                    if url and download_file_silent(url, target_path):
                        action_taken = 'updated'
            return index, target_path, status, action_taken
        completed_counter = 0
        max_threads = 10
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            futures = {
                executor.submit(process_single_file, idx, fname, finfo): (idx, fname)
                for idx, (fname, finfo) in enumerate(items_list, 1)
            }
            for future in as_completed(futures):
                completed_counter += 1
                remaining_items = total_items - completed_counter
                idx, target_path, status, action = future.result()
                if action == 'downloaded':
                    downloaded_count += 1
                elif action == 'updated':
                    updated_count += 1
                ui.update(completed_counter, total_items, target_path, status, remaining_items)
                ui.complete_item(completed_counter, total_items, target_path, status, remaining_items)
        ui.finish(hold_time=1.0)
        print(f"\n{color.GREEN}[+] PROCESS COMPLETED! Summary: {downloaded_count} downloaded, {updated_count} updated.{color.RESET}")
    except KeyboardInterrupt:
        ui.finish(hold_time=0.5)
        print(f"\n{color.RED}[!] Process cancelled by user.{color.RESET}")
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()
if __name__ == "__main__":
    run()
