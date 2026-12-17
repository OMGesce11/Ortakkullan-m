"""Ortak Kontrol - Ana Bilgisayar GUI'si (Tkinter).

Tkinter yoksa (basit/goruntuusuz sistemler) server.py konsol moduna duser.
"""

import queue
import socket
import threading
import tkinter as tk
from tkinter import ttk

import uvicorn

from server import CLIENTS_EXPORT, STATS, HOST, PORT, app

BG = "#0f1117"
PANEL = "#1a1d27"
TEXT = "#e8eaf0"
MUTED = "#9aa0b0"
ACCENT = "#4f8cff"
GREEN = "#2ecc71"
RED = "#e74c3c"


def local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


class HostGUI:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Ortak Kontrol - Ana Bilgisayar")
        self.root.configure(bg=BG)
        self.root.geometry("460x540")
        self.root.minsize(420, 480)

        self.server = uvicorn.Server(
            uvicorn.Config(app, host=HOST, port=PORT, log_level="warning")
        )
        self.server_thread = None
        self.log_queue = queue.Queue()

        self._build_ui()
        self._start_server()
        self.root.after(1000, self._refresh)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _build_ui(self) -> None:
        pad = {"padx": 16, "pady": 6}

        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", **pad)
        tk.Label(header, text="Ortak Kontrol", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=TEXT).pack(side="left")
        self.status_dot = tk.Label(header, text="●", font=("Segoe UI", 14),
                                   bg=BG, fg=RED)
        self.status_dot.pack(side="left", padx=(10, 0))
        self.status_text = tk.Label(header, text="Durduruldu", font=("Segoe UI", 10),
                                    bg=BG, fg=MUTED)
        self.status_text.pack(side="left", padx=(4, 0))

        urls = tk.Frame(self.root, bg=PANEL, padx=12, pady=10)
        urls.pack(fill="x", padx=16, pady=(10, 4))
        tk.Label(urls, text="Bağlantı Adresleri", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=MUTED).pack(anchor="w")
        self.url_labels = []
        for text in [f"Bu bilgisayar:  http://localhost:{PORT}",
                     f"Aynı ağ:  http://{local_ip()}:{PORT}"]:
            tk.Label(urls, text=text, font=("Consolas", 11),
                     bg=PANEL, fg=ACCENT).pack(anchor="w", pady=(4, 0))
            self.url_labels.append(text)

        users_frame = tk.Frame(self.root, bg=PANEL, padx=12, pady=10)
        users_frame.pack(fill="both", expand=True, padx=16, pady=(8, 4))
        tk.Label(users_frame, text="Bağlı Kullanıcılar", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=MUTED).pack(anchor="w")
        self.users_list = tk.Listbox(users_frame, bg=PANEL, fg=TEXT,
                                     selectbackground=ACCENT, relief="flat",
                                     font=("Segoe UI", 11), height=6)
        self.users_list.pack(fill="both", expand=True, pady=(4, 0))

        info = tk.Frame(self.root, bg=BG)
        info.pack(fill="x", padx=16, pady=(4, 4))
        self.fps_label = tk.Label(info, text="Ekran akışı: —", font=("Segoe UI", 10),
                                  bg=BG, fg=MUTED)
        self.fps_label.pack(side="left")
        self.client_label = tk.Label(info, text="Bağlı: 0", font=("Segoe UI", 10),
                                     bg=BG, fg=MUTED)
        self.client_label.pack(side="right")

        self.toggle_btn = tk.Button(self.root, text="Sunucuyu Durdur",
                                    font=("Segoe UI", 11, "bold"),
                                    bg=ACCENT, fg="white", relief="flat",
                                    padx=16, pady=8, cursor="hand2",
                                    command=self._toggle_server)
        self.toggle_btn.pack(fill="x", padx=16, pady=(8, 4))

        hint = tk.Label(self.root,
                        text="İstemciler yukarıdaki adresi tarayıcıda açar.\n"
                             "Kapatırsanız sunucu da durdurulur.",
                        font=("Segoe UI", 9), bg=BG, fg=MUTED, justify="left")
        hint.pack(anchor="w", padx=16, pady=(2, 12))

    def _start_server(self) -> None:
        if self.server_thread and self.server_thread.is_alive():
            return
        self.server = uvicorn.Server(
            uvicorn.Config(app, host=HOST, port=PORT, log_level="warning")
        )
        self.server_thread = threading.Thread(target=self.server.run, daemon=True)
        self.server_thread.start()
        self.status_dot.config(fg=GREEN)
        self.status_text.config(text="Çalışıyor")
        self.toggle_btn.config(text="Sunucuyu Durdur", bg=RED)

    def _stop_server(self) -> None:
        self.server.should_exit = True
        self.status_dot.config(fg=RED)
        self.status_text.config(text="Durduruldu")
        self.toggle_btn.config(text="Sunucuyu Başlat", bg=ACCENT)

    def _toggle_server(self) -> None:
        if self.server_thread and self.server_thread.is_alive() \
                and not self.server.should_exit:
            self._stop_server()
        else:
            self._start_server()

    def _refresh(self) -> None:
        clients = list(CLIENTS_EXPORT())
        self.users_list.delete(0, tk.END)
        for c in clients:
            self.users_list.insert(tk.END, f"●  {c['name']}   ({c['color']})")
        for i, c in enumerate(clients):
            self.users_list.itemconfig(i, foreground=c["color"])
        fps = STATS.get("fps")
        self.fps_label.config(
            text=f"Ekran akışı: {fps:.0f} fps" if fps else "Ekran akışı: —")
        self.client_label.config(text=f"Bağlı: {len(clients)}")
        running = self.server_thread and self.server_thread.is_alive() \
            and not self.server.should_exit
        if running:
            self.status_dot.config(fg=GREEN)
            self.status_text.config(text="Çalışıyor")
        self.root.after(1000, self._refresh)

    def _on_close(self) -> None:
        try:
            self.server.should_exit = True
        finally:
            self.root.destroy()


def run() -> None:
    HostGUI()


if __name__ == "__main__":
    run()
