import os
import time
import shutil
import sys
class TerminalProgressUI:
    def __init__(self, ascii_art_path="star.txt"):
        self.RED = "\033[91m"
        self.GREEN = "\033[92m"
        self.CYAN = "\033[96m"
        self.YELLOW = "\033[93m"
        self.RESET = "\033[0m"
        self.ascii_art_path = ascii_art_path
        self.ascii_art = self._load_ascii_art()
        self.global_spinner_idx = 0
        self.completed_files = []
    def _hide_cursor(self):
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()
    def _show_cursor(self):
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()
    def _get_terminal_size(self):
        size = shutil.get_terminal_size(fallback=(80, 24))
        return size.columns, size.lines
    def _load_ascii_art(self):
        if os.path.exists(self.ascii_art_path):
            try:
                with open(self.ascii_art_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    return content.splitlines()
            except:
                pass
        return [
            "  ★  ",
            " ⋆★⋆ "
        ]
    def draw_progress(self, current_index, total_items, filepath, file_size_str, remaining_items):
        spinners = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        current_spinner = spinners[self.global_spinner_idx % len(spinners)]
        bar_length = 20
        progress = current_index / total_items if total_items > 0 else 0
        filled_len = int(round(progress * bar_length))
        empty_len = bar_length - filled_len
        percent = int(progress * 100)
        os.system('cls' if os.name == 'nt' else 'clear')
        cols, lines = self._get_terminal_size()
        filename = os.path.basename(filepath)
        directory = os.path.dirname(filepath) or "root"
        raw_bar_line = f"{'■' * filled_len}{'□' * empty_len} {percent}%"
        bar_line = f"{self.GREEN}{'■' * filled_len}{self.RESET}{self.RED}{'□' * empty_len}{self.RESET} {percent}%"
        spinner_line = f"{self.GREEN}{current_spinner}{self.RESET} {directory}/{filename} ({file_size_str})"
        info_line = f"📦 Total: {total_items}  |  ⏳ Remaining: {remaining_items}"
        max_history_slots = 10
        ascii_lines_count = len(self.ascii_art)
        needed_lines_with_art = ascii_lines_count + 1 + 1 + max_history_slots + 1 + 2
        needed_lines_without_art = 1 + 1 + max_history_slots + 1 + 2
        show_art = True
        if lines < needed_lines_with_art:
            show_art = False
            total_allocated_lines = needed_lines_without_art
        else:
            total_allocated_lines = needed_lines_with_art
        top_padding = max(0, ((lines - total_allocated_lines) // 2))
        print("\n" * top_padding, end="")
        if show_art:
            colors_cycle = [self.YELLOW, self.CYAN, self.GREEN, self.RED]
            active_color = colors_cycle[self.global_spinner_idx % len(colors_cycle)]
            for line in self.ascii_art:
                print(f"{active_color}{line}{self.RESET}".center(cols + len(active_color) + len(self.RESET)))
            print()
        print(f"{self.CYAN}{info_line}{self.RESET}".center(cols + len(self.CYAN) + len(self.RESET)))
        print()
        recent_files = self.completed_files[-max_history_slots:]
        for i in range(max_history_slots):
            if i < len(recent_files):
                comp_path, comp_size = recent_files[i]
                comp_line = f"✔ {comp_path} ({comp_size})"
                print(comp_line.center(cols))
            else:
                print()
        print()
        padding_spaces = (cols - len(raw_bar_line)) // 2
        print(" " * max(0, padding_spaces) + bar_line)
        max_len = cols - 4
        display_spinner_line = spinner_line
        if len(spinner_line.replace(self.GREEN, "").replace(self.RESET, "")) > max_len:
            display_spinner_line = f"{self.GREEN}{current_spinner}{self.RESET} {filename} ({file_size_str})"
        print(display_spinner_line.center(cols + len(self.GREEN) + len(self.RESET)))
    def start(self):
        self._hide_cursor()
        self.completed_files = []
        self.global_spinner_idx = 0
    def update(self, current_index, total_items, filepath, file_size_str, remaining_items, steps=3):
        for _ in range(steps):
            self.global_spinner_idx += 1
            self.draw_progress(current_index - 1, total_items, filepath, file_size_str, remaining_items + 1)
            time.sleep(0.12)
    def complete_item(self, current_index, total_items, filepath, file_size_str, remaining_items):
        self.completed_files.append((filepath, file_size_str))
        self.global_spinner_idx += 1
        self.draw_progress(current_index, total_items, filepath, file_size_str, remaining_items)
        time.sleep(0.25)
    def finish(self, hold_time=2.0):
        time.sleep(hold_time)
        self._show_cursor()
