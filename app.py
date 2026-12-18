"""twins - find duplicate files by size and SHA-256, and move extra copies to a trash folder."""
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk

APP = "twins"


def config_dir():
    """Return (and create) the per-user config directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP)
    os.makedirs(path, exist_ok=True)
    return path


def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return "%d B" % size if unit == "B" else "%.1f %s" % (size, unit)
        size /= 1024.0


def sha256_of(path, cancel=None):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            if cancel is not None and cancel.is_set():
                return None
            digest.update(block)
    return digest.hexdigest()


def find_duplicates(root, report=lambda text: None, cancel=None):
    """Return [(size, hash, [paths])] for groups of identical files, largest waste first."""
    by_size = {}
    for folder, _dirs, files in os.walk(root):
        for name in files:
            path = os.path.join(folder, name)
            try:
                if os.path.islink(path):
                    continue
                size = os.path.getsize(path)
            except OSError:
                continue
            if size:
                by_size.setdefault(size, []).append(path)
        report("Listing files... %d size classes" % len(by_size))
        if cancel is not None and cancel.is_set():
            return []
    candidates = [(s, p) for s, p in by_size.items() if len(p) > 1]
    groups, done = [], 0
    total = sum(len(p) for _, p in candidates)
    for size, paths in candidates:
        by_hash = {}
        for path in paths:
            done += 1
            report("Hashing %d of %d" % (done, total))
            try:
                digest = sha256_of(path, cancel)
            except OSError:
                continue
            if digest is None:
                return []
            by_hash.setdefault(digest, []).append(path)
        groups += [(size, h, sorted(p)) for h, p in by_hash.items() if len(p) > 1]
    return sorted(groups, key=lambda g: g[0] * (len(g[2]) - 1), reverse=True)


def unique_destination(folder, name):
    target, n = os.path.join(folder, name), 1
    stem, ext = os.path.splitext(name)
    while os.path.exists(target):
        target = os.path.join(folder, "%s (%d)%s" % (stem, n, ext))
        n += 1
    return target


def reveal(path):
    """Show the file in the system file manager where possible."""
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        elif os.name == "nt":
            subprocess.Popen(["explorer", "/select,", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path)])
        return True
    except OSError:
        return False


class Twins(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=8)
        self.pack(fill="both", expand=True)
        self.root = root
        self.trash = os.path.join(config_dir(), "trash")
        self.inbox, self.cancel, self.worker, self.folder = queue.Queue(), threading.Event(), None, ""
        self.groups = {}
        self.status = tk.StringVar(value="Choose a folder and press Scan.")
        self.build()
        root.bind("<Control-o>", lambda e: self.choose())
        root.bind("<Control-r>", lambda e: self.reveal_selected())
        root.bind("<Delete>", lambda e: self.trash_selected())
        self.poll()

    def build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        for text, command in (("Choose folder...", self.choose), ("Scan", self.scan), ("Stop", self.cancel.set)):
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 4))
        ttk.Button(bar, text="Move selected to trash folder", command=self.trash_selected).pack(side="right")
        ttk.Button(bar, text="Reveal", command=self.reveal_selected).pack(side="right", padx=4)
        ttk.Button(bar, text="Select extras", command=self.select_extras).pack(side="right")
        self.tree = ttk.Treeview(self, columns=("size",), selectmode="extended", height=18)
        self.tree.heading("#0", text="Group / path")
        self.tree.heading("size", text="Size")
        self.tree.column("#0", width=560)
        self.tree.column("size", width=90, anchor="e")
        self.tree.pack(fill="both", expand=True, pady=6)
        ttk.Label(self, textvariable=self.status).pack(fill="x")

    def choose(self):
        path = filedialog.askdirectory()
        if path:
            self.folder = path
            self.scan()

    def scan(self):
        if not self.folder or (self.worker and self.worker.is_alive()):
            return
        self.cancel.clear()
        self.tree.delete(*self.tree.get_children())
        self.groups = {}
        self.worker = threading.Thread(target=self.run_scan, args=(self.folder,), daemon=True)
        self.worker.start()

    def run_scan(self, folder):
        result = find_duplicates(folder, lambda t: self.inbox.put(("status", t)), self.cancel)
        self.inbox.put(("done", result))

    def poll(self):
        try:
            while True:
                kind, payload = self.inbox.get_nowait()
                if kind == "status":
                    self.status.set(payload)
                else:
                    self.show(payload)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def show(self, groups):
        wasted = 0
        for number, (size, digest, paths) in enumerate(groups, 1):
            parent = self.tree.insert("", "end", text="Group %d: %d copies, %s" % (number, len(paths), digest[:12]),
                                      values=(human(size),), open=True)
            self.groups[parent] = paths
            wasted += size * (len(paths) - 1)
            for path in paths:
                self.tree.insert(parent, "end", text=path, values=(human(size),))
        self.status.set("%d group(s) of duplicates, %s reclaimable." % (len(groups), human(wasted)) if groups
                        else "No duplicates found (or scan stopped).")

    def selected_files(self):
        return [self.tree.item(i, "text") for i in self.tree.selection() if i not in self.groups]

    def select_extras(self):
        self.tree.selection_set([c for g in self.groups for c in self.tree.get_children(g)[1:]])

    def reveal_selected(self):
        files = self.selected_files()
        if files and not reveal(files[0]):
            self.status.set("Could not open a file manager here.")

    def trash_selected(self):
        files = set(self.selected_files())
        if not files:
            return
        for group, paths in self.groups.items():
            if set(paths) <= files:
                self.status.set("Keep at least one copy in every group; nothing was moved.")
                return
        batch = os.path.join(self.trash, time.strftime("%Y%m%d-%H%M%S"))
        os.makedirs(batch, exist_ok=True)
        moved = {}
        for path in files:
            try:
                dest = unique_destination(batch, os.path.basename(path))
                shutil.move(path, dest)
                moved[dest] = path
            except OSError as exc:
                self.status.set("Failed on %s: %s" % (path, exc))
        with open(os.path.join(batch, "origins.json"), "w", encoding="utf-8") as handle:
            json.dump(moved, handle, indent=1)
        self.status.set("Moved %d file(s) to %s" % (len(moved), batch))
        self.scan()


def main():
    root = tk.Tk()
    root.title("twins")
    root.minsize(680, 460)
    Twins(root)
    root.mainloop()


if __name__ == "__main__":
    main()
