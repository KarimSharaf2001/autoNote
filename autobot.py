import pyautogui
import requests
import time
import os
import sys
import subprocess
import logging
import pygetwindow as gw
import pyperclip
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("automation_bot.log"),
        logging.StreamHandler(sys.stdout),
    ],
)

class NotepadAutomationBot:
    def __init__(self, input_mode='p'):
        self.api_base_url = "https://jsonplaceholder.typicode.com/posts"
        self.desktop_path = Path.home() / "Desktop"
        self.project_dir = self.desktop_path / "tjm-project"
        self.notepad_window = None
        self.notepad_proc = None
        self.input_mode = input_mode
        pyautogui.PAUSE = 0.1
        pyautogui.FAILSAFE = True
        logging.info(f"Bot initialized with input_mode={self.input_mode}")
        
    def clear_notepad_session_powershell(self):
        logging.info("Clearing Notepad session data...")
        powershell_script = '''
        Get-Process notepad -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 2
        $sessionPaths = @(
            "$env:LOCALAPPDATA\\Packages\\Microsoft.WindowsNotepad_8wekyb3d8bbwe\\LocalState",
            "$env:LOCALAPPDATA\\Microsoft\\Windows\\Notepad",
            "$env:APPDATA\\Microsoft\\Windows\\Notepad"
        )
        foreach ($path in $sessionPaths) {
            if (Test-Path $path) {
                try {
                    Remove-Item "$path\\*" -Recurse -Force -ErrorAction SilentlyContinue
                } catch {}
            }
        }
        '''
        try:
            result = subprocess.run(["powershell", "-Command", powershell_script], check=True, capture_output=True, text=True)
            logging.info("Notepad session cleared successfully")
            if result.stdout:
                logging.info(f"PowerShell output: {result.stdout.strip()}")
            return True
        except subprocess.CalledProcessError as e:
            logging.error(f"PowerShell session clear failed: {e}")
            logging.error(f"Error output: {e.stderr}")
            return False
        except Exception as e:
            logging.error(f"Unexpected error clearing session: {e}")
            return False

    def kill_existing_notepads(self):
        try:
            logging.info("Killing existing Notepad processes...")
            os.system("taskkill /f /im notepad.exe >nul 2>&1")
            time.sleep(1)
            logging.info("All Notepad processes terminated")
            return True
        except Exception as e:
            logging.error(f"Failed to kill Notepad processes: {e}")
            return False

    def setup_project_directory(self):
        try:
            self.project_dir.mkdir(exist_ok=True)
            logging.info(f"Project dir ready: {self.project_dir}")
            return True
        except Exception as e:
            logging.error(f"Failed to create project directory: {e}")
            return False

    def fetch_posts(self, num_posts=10):
        try:
            logging.info(f"Fetching {num_posts} posts from API...")
            response = requests.get(f"{self.api_base_url}?_limit={num_posts}")
            response.raise_for_status()
            posts = response.json()
            logging.info(f"Fetched {len(posts)} posts")
            return posts
        except Exception as e:
            logging.error(f"API fetch failed: {e}")
            return None

    def launch_notepad(self):
        try:
            logging.info("Launching Notepad...")
            self.notepad_proc = subprocess.Popen(["notepad.exe"])
            time.sleep(2)
            windows = gw.getWindowsWithTitle("Untitled - Notepad")
            if windows:
                self.notepad_window = windows[0]
                self.notepad_window.activate()
                time.sleep(0.5)
                logging.info("Notepad launched")
                return True
            logging.error("No Notepad window found")
            return False
        except Exception as e:
            logging.error(f"Launch failed: {e}")
            return False

    def focus_notepad(self):
        try:
            if not self.notepad_window:
                return False
            if not self.notepad_window.isActive:
                self.notepad_window.activate()
                time.sleep(0.3)
            return True
        except Exception as e:
            logging.error(f"Focus failed: {e}")
            return False

    def close_notepad(self):
        try:
            if self.notepad_window:
                self.focus_notepad()
                pyautogui.hotkey("alt", "f4")
                time.sleep(1)
                windows = gw.getWindowsWithTitle("Notepad")
                if any("Notepad" in w.title and w != self.notepad_window for w in windows):
                    pyautogui.press("left")
                    pyautogui.press("enter")
                    time.sleep(0.5)
                self.notepad_window = None
                logging.info("Closed Notepad")
                return True
            return False
        except Exception as e:
            logging.error(f"Close failed: {e}")
            return False

    def clear_notepad(self):
        self.focus_notepad()
        pyautogui.hotkey("ctrl", "a")
        pyautogui.press("backspace")
        time.sleep(0.2)

    def input_text(self, text):
        self.focus_notepad()
        if self.input_mode == 'p':
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.5)
            pyperclip.copy("")
            logging.info("Pasted text into Notepad")
        else:
            self.focus_notepad()
            pyautogui.typewrite(text, interval=0.2)
            logging.info("Typed text into Notepad")

    def save_document(self, filepath: Path):
        try:
            self.focus_notepad()
            pyautogui.hotkey("ctrl", "s")
            time.sleep(0.4)
            pyautogui.typewrite(str(filepath))
            pyautogui.press("enter")
            time.sleep(0.6)
            pyautogui.press("left")
            pyautogui.press("enter")
            time.sleep(0.4)
            logging.info(f"Saved: {filepath}")
            return True
        except Exception as e:
            logging.error(f"Save failed: {e}")
            return False

    def format_blog_post(self, post):
        post_id = post.get("id", "unknown")
        title = post.get("title", "").title()
        body = post.get("body", "")
        return f"""BLOG POST #{post_id}

TITLE: {title}

CONTENT:
{body}

---
Post ID: {post_id}
Source: JSONPlaceholder API
Generated by: AutoNote Bot
"""

    def process_single_post(self, post):
        post_id = post.get("id", "unknown")
        filepath = self.project_dir / f"post {post_id}.txt"
        try:
            if not self.launch_notepad():
                return False
            formatted = self.format_blog_post(post)
            self.clear_notepad()
            self.input_text(formatted)
            self.save_document(filepath)
            self.close_notepad()
            logging.info(f"Processed post {post_id}")
            return True
        except Exception as e:
            logging.error(f"Error processing post {post_id}: {e}")
            return False

    def run_automation(self, num_posts=10):
        if not self.clear_notepad_session_powershell():
            logging.warning("Failed to clear session data, continuing anyway...")
        if not self.setup_project_directory():
            return False
        posts = self.fetch_posts(num_posts)
        if not posts:
            return False
        success = 0
        for i, post in enumerate(posts):
            logging.info(f"Post {i+1}/{len(posts)}")
            if self.process_single_post(post):
                success += 1
            time.sleep(0.5)
        logging.info(f"Done. {success}/{len(posts)} posts processed.")
        self.clear_notepad_session_powershell()
        return success > 0

def main():
    print("=== AutoNote with Typing/Pasting Option ===")
    mode = input("Select input mode - type (t) or paste (p): ").strip().lower()
    if mode not in ['t', 'p']:
        print("Invalid input, defaulting to paste (p)")
        mode = 'p'
    bot = NotepadAutomationBot(input_mode=mode)
    bot.kill_existing_notepads()
    logging.info("Starting with fresh Notepad session...")
    bot.clear_notepad_session_powershell()
    try:
        num_posts = input("How many posts? (default 10): ").strip()
        num_posts = int(num_posts) if num_posts else 10
        if num_posts < 1 or num_posts > 100:
            print("Number must be 1–100")
            return
    except ValueError:
        print("Invalid number")
        return
    confirm = input(f"Proceed with {num_posts} posts using {mode}? (y/N): ").strip().lower()
    if confirm != "y":
        print("Cancelled")
        return
    if bot.run_automation(num_posts):
        print("Completed successfully! Check Desktop/tjm-project/")
    else:
        print("Failed. See automation_bot.log")
    bot.kill_existing_notepads()

if __name__ == "__main__":
    main()
