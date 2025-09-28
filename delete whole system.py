import sys
import os
import time
import random
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

DO_SHUTDOWN = True
SIMULATED_FILES = 120
SIMULATED_DURATION = 12.0
PLATFORM = sys.platform

def get_shutdown_command():
    if PLATFORM.startswith("win"):
        return ["shutdown", "/s", "/t", "5"]
    elif PLATFORM.startswith("linux"):
        return ["systemctl", "poweroff"]
    elif PLATFORM.startswith("darwin"):
        return ["osascript", "-e", 'tell application "System Events" to shut down']
    else:
        return None

class FakeDeleteApp:
    def __init__(self, root):
        self.root = root
        root.title("System Cleaner")
        root.geometry("620x420")
        root.resizable(False, False)

        self.mainframe = ttk.Frame(root, padding=12)
        self.mainframe.pack(fill="both", expand=True)

        title = ttk.Label(self.mainframe, text="System Cleaner", font=("Segoe UI", 18, "bold"))
        title.pack(anchor="center", pady=(0,10))

        subtitle = ttk.Label(self.mainframe, text="WARNING: This simulation will pretend to remove system files.", wraplength=580)
        subtitle.pack(anchor="center", pady=(0,10))

        self.info = ttk.Label(self.mainframe, text="Do you want to delete the whole system?", font=("Segoe UI", 12))
        self.info.pack(anchor="center", pady=(6,12))

        btn_frame = ttk.Frame(self.mainframe)
        btn_frame.pack()

        yes_btn = ttk.Button(btn_frame, text="Yes — Show me", command=self.confirm_and_start)
        yes_btn.grid(row=0, column=0, padx=10)

        no_btn = ttk.Button(btn_frame, text="No — Cancel", command=self.cancel)
        no_btn.grid(row=0, column=1, padx=10)

        self.shutdown_var = tk.BooleanVar(value=DO_SHUTDOWN)
        cb = ttk.Checkbutton(self.mainframe, text="Actually shut down when finished", variable=self.shutdown_var)
        cb.pack(pady=(12,0))

        self.status_frame = ttk.Frame(self.mainframe)
        self.listbox = tk.Listbox(self.status_frame, height=12, width=85)
        self.scrollbar = ttk.Scrollbar(self.status_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.config(yscrollcommand=self.scrollbar.set)
        self.progress = ttk.Progressbar(self.mainframe, orient="horizontal", length=560, mode="determinate")
        self.cancel_sim_btn = ttk.Button(self.mainframe, text="Cancel Simulation", command=self.cancel_simulation)
        self.simulating = False
        self._after_id = None

    def cancel(self):
        self.root.destroy()

    def confirm_and_start(self):
        ans = messagebox.askyesno(
            "Final confirmation",
            "This program will only simulate deletes (it will not delete files).\n"
            "If you keep 'Actually shut down when finished' checked, it will attempt to shut down your computer afterward.\n\n"
            "Type YES in the next prompt to continue."
        )
        if not ans:
            return
        typed = simpledialog.askstring("Type to confirm", "Type YES (capital letters) to start the fake deletion:")
        if typed != "YES":
            messagebox.showinfo("Aborted", "Confirmation failed. Aborting.")
            return
        self.start_simulation()

    def start_simulation(self):
        self.simulating = True
        self.status_frame.pack(pady=(12,6))
        self.listbox.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.progress.pack(pady=(6,6))
        self.cancel_sim_btn.pack(pady=(2,6))
        self.fake_files = generate_fake_paths(SIMULATED_FILES)
        self.total = len(self.fake_files)
        self.current = 0
        self.progress["maximum"] = self.total
        self.start_time = time.time()
        self.end_time = self.start_time + SIMULATED_DURATION
        self.step_delay = SIMULATED_DURATION / max(1, self.total)
        self._update_once()

    def _update_once(self):
        if not self.simulating:
            return
        if self.current >= self.total:
            self._finish_simulation()
            return
        items_this_tick = 1
        for _ in range(items_this_tick):
            if self.current >= self.total:
                break
            fname = self.fake_files[self.current]
            self.listbox.insert("end", f"Removing: {fname}")
            self.listbox.yview_moveto(1.0)
            self.current += 1
            self.progress["value"] = self.current
        self._after_id = self.root.after(int(self.step_delay * 1000), self._update_once)

    def cancel_simulation(self):
        if not self.simulating:
            return
        if messagebox.askyesno("Cancel", "Stop the fake deletion now?"):
            self.simulating = False
            if self._after_id:
                self.root.after_cancel(self._after_id)
            messagebox.showinfo("Stopped", "Simulation stopped. No shutdown will be issued.")

    def _finish_simulation(self):
        self.simulating = False
        messagebox.showinfo("Done", "Fake deletion complete.\n(Again: no real files were deleted.)")
        if self.shutdown_var.get():
            cmd = get_shutdown_command()
            if cmd is None:
                messagebox.showwarning("Shutdown not supported", "Your platform is not recognized. The program will exit without shutting down.")
                self.root.destroy()
                return
            if not messagebox.askyesno("Shutdown now?", "The system will now attempt to shut down. Continue?"):
                self.root.destroy()
                return
            try:
                subprocess.Popen(cmd)
            except Exception as e:
                messagebox.showerror("Shutdown failed", f"Attempt to shut down failed: {e}\nYou can shut down manually.")
            finally:
                self.root.destroy()
        else:
            messagebox.showinfo("Finished", "Simulation finished. Shutdown was disabled.")
            self.root.destroy()

def generate_fake_paths(n):
    prefixes = [
        "C:\\Windows\\System32", "C:\\Users\\Admin\\Documents", "/usr/lib", "/etc/ssh",
        "/var/log", "/home/user/.config", "/Library/Preferences",
        "C:\\Program Files\\Common Files", "/boot",
    ]
    filenames = [
        "kernel32.dll", "ntoskrnl.exe", "passwd", "shadow", "config.sys",
        "bootmgr", "vmlinuz", "initrd.img", "explorer.exe", "hosts",
        "ssh_config", "sshd_config", "com.apple.logging", "registry.dat",
        "userprofile.dat", "ntuser.dat", "system.hiv", "boot.ini"
    ]
    out = []
    for i in range(n):
        pre = random.choice(prefixes)
        name = random.choice(filenames)
        suf = f".{random.choice(['bak','old','tmp','001','cfg','bkp'])}" if random.random() < 0.3 else ""
        mid = ""
        if random.random() < 0.6:
            mid = "/" + "/".join(random.choices(["drivers","modules","bin","lib","cache","drivers","system32"], k=random.randint(0,2)))
        if pre.startswith("C:"):
            p = pre + mid.replace("/", "\\") + "\\" + name + suf
        else:
            p = pre + mid + "/" + name + suf
        out.append(p)
    return out

def main():
    root = tk.Tk()
    app = FakeDeleteApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
