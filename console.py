import socket
import ssl
import threading
import random
import os
import subprocess
import tempfile
import ipaddress
import tkinter as tk
from tkinter import messagebox


SERVER_IP = "127.0.0.1"
PORT = 5000
SERVER_PASSWORD = "123"
BASE_DIR = os.path.dirname(__file__)
CERT_FILE = os.path.join(BASE_DIR, "server.crt")
KEY_FILE = os.path.join(BASE_DIR, "server.key")


def ask_server_config(default_ip, default_port, default_password):
    result = {}

    theme = {
        "bg": "#111827",
        "panel": "#1f2937",
        "border": "#334155",
        "title": "#f9fafb",
        "text": "#e5e7eb",
        "muted": "#94a3b8",
        "entry_bg": "#0f172a",
        "entry_fg": "#f8fafc",
        "entry_border": "#475569",
        "focus": "#38bdf8",
        "primary": "#0ea5e9",
        "primary_active": "#0284c7",
        "secondary": "#374151",
        "secondary_active": "#4b5563",
    }

    root = tk.Tk()
    root.title("Secure Chat Server Setup")
    root.resizable(False, False)
    root.configure(bg=theme["bg"])
    root.geometry("520x360")

    # Center the window on screen.
    root.update_idletasks()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = int((screen_w - 520) / 2)
    y = int((screen_h - 360) / 2)
    root.geometry(f"520x360+{x}+{y}")

    outer = tk.Frame(root, bg=theme["bg"], padx=22, pady=22)
    outer.pack(fill="both", expand=True)

    main = tk.Frame(
        outer,
        bg=theme["panel"],
        padx=20,
        pady=18,
        highlightbackground=theme["border"],
        highlightthickness=1,
    )
    main.pack(fill="both", expand=True)

    tk.Label(
        main,
        text="Secure Chat Server",
        bg=theme["panel"],
        fg=theme["title"],
        font=("Segoe UI", 15, "bold"),
    ).grid(row=0, column=0, columnspan=2, sticky="w")

    tk.Label(
        main,
        text="Set server endpoint and access password",
        bg=theme["panel"],
        fg=theme["muted"],
        font=("Segoe UI", 9),
    ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 14))

    tk.Label(main, text="Bind IP", bg=theme["panel"], fg=theme["text"], font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w", pady=6)
    tk.Label(main, text="Port", bg=theme["panel"], fg=theme["text"], font=("Segoe UI", 10, "bold")).grid(row=3, column=0, sticky="w", pady=6)
    tk.Label(main, text="Server Password", bg=theme["panel"], fg=theme["text"], font=("Segoe UI", 10, "bold")).grid(row=4, column=0, sticky="w", pady=6)

    ip_var = tk.StringVar(value=default_ip)
    port_var = tk.StringVar(value=str(default_port))
    pwd_var = tk.StringVar(value=default_password)

    entry_style = {
        "width": 30,
        "font": ("Segoe UI", 10),
        "relief": "flat",
        "bg": theme["entry_bg"],
        "fg": theme["entry_fg"],
        "insertbackground": theme["entry_fg"],
        "highlightthickness": 1,
        "highlightbackground": theme["entry_border"],
        "highlightcolor": theme["focus"],
        "bd": 0,
    }

    ip_entry = tk.Entry(main, textvariable=ip_var, **entry_style)
    port_entry = tk.Entry(main, textvariable=port_var, **entry_style)
    pwd_entry = tk.Entry(main, textvariable=pwd_var, show="*", **entry_style)

    ip_entry.grid(row=2, column=1, padx=(12, 0), pady=6, ipady=6, sticky="ew")
    port_entry.grid(row=3, column=1, padx=(12, 0), pady=6, ipady=6, sticky="ew")
    pwd_entry.grid(row=4, column=1, padx=(12, 0), pady=6, ipady=6, sticky="ew")

    try:
        local_ip = socket.gethostbyname(socket.gethostname())
    except OSError:
        local_ip = "Unavailable"

    tk.Label(
        main,
        text=f"Local host IP: {local_ip}",
        bg=theme["panel"],
        fg=theme["muted"],
        font=("Segoe UI", 9),
    ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def on_start():
        ip = ip_var.get().strip()
        port_text = port_var.get().strip()
        password = pwd_var.get().strip()

        if not ip or not port_text or not password:
            messagebox.showwarning("Invalid Input", "Fill IP, port and password.")
            return

        try:
            ipaddress.ip_address(ip)
        except ValueError:
            messagebox.showwarning("Invalid IP", "Enter a valid IPv4 or IPv6 address.")
            return

        try:
            port = int(port_text)
            if port < 1 or port > 65535:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid Port", "Port must be a number between 1 and 65535.")
            return

        result["ip"] = ip
        result["port"] = port
        result["password"] = password
        root.destroy()

    def on_cancel():
        root.destroy()

    button_row = tk.Frame(main, bg=theme["panel"])
    button_row.grid(row=6, column=0, columnspan=2, sticky="e", pady=(18, 0))

    tk.Button(
        button_row,
        text="Start Server",
        command=on_start,
        bg=theme["primary"],
        fg="white",
        activebackground=theme["primary_active"],
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        font=("Segoe UI", 10, "bold"),
        padx=14,
        pady=7,
        bd=0,
    ).pack(side="right")

    tk.Button(
        button_row,
        text="Cancel",
        command=on_cancel,
        bg=theme["secondary"],
        fg=theme["text"],
        activebackground=theme["secondary_active"],
        activeforeground=theme["title"],
        cursor="hand2",
        font=("Segoe UI", 10),
        relief="flat",
        padx=14,
        pady=7,
        bd=0,
    ).pack(side="right", padx=(0, 10))

    main.grid_columnconfigure(0, weight=0)
    main.grid_columnconfigure(1, weight=1)

    root.bind("<Return>", lambda _event: on_start())
    root.bind("<Escape>", lambda _event: on_cancel())
    ip_entry.focus_set()

    root.mainloop()

    if not result:
        raise SystemExit("Server start cancelled.")

    return result["ip"], result["port"], result["password"]


def ensure_tls_material():
    if os.path.exists(CERT_FILE) and os.path.exists(KEY_FILE):
        return

    cfg_path = None
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".cnf", encoding="utf-8") as cfg:
            cfg.write(
                "[req]\n"
                "distinguished_name=req_distinguished_name\n"
                "x509_extensions=v3_req\n"
                "prompt=no\n\n"
                "[req_distinguished_name]\n"
                "CN=localhost\n\n"
                "[v3_req]\n"
                "subjectAltName=@alt_names\n\n"
                "[alt_names]\n"
                "DNS.1=localhost\n"
                "IP.1=127.0.0.1\n"
            )
            cfg_path = cfg.name

        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-keyout",
                "server.key",
                "-out",
                "server.crt",
                "-days",
                "365",
                "-nodes",
                "-config",
                cfg_path,
            ],
            check=True,
            cwd=BASE_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        print("Generated local TLS certificate: server.crt / server.key")
    except Exception as e:
        raise FileNotFoundError(
            "TLS certificate files not found. Install OpenSSL or create files manually in this folder:\n"
            "openssl req -x509 -newkey rsa:2048 -keyout server.key -out server.crt "
            "-days 365 -nodes -subj \"/CN=localhost\"\n"
            f"Details: {e}"
        )
    finally:
        if cfg_path and os.path.exists(cfg_path):
            try:
                os.remove(cfg_path)
            except OSError:
                pass


clients = {}            # conn → name
colors = {}             # name → color
moods = {}              # name → mood
lock = threading.Lock()


def broadcast(msg, sender=None):
    with lock:
        for conn in clients:
            if conn != sender:
                try:
                    conn.sendall(msg.encode())
                except:
                    pass


def handle_client(conn, addr):

    # Ask password
    conn.sendall("PASSWORD:".encode())
    pwd = conn.recv(1024).decode().strip()

    if pwd != SERVER_PASSWORD:
        conn.sendall("WRONG".encode())
        conn.close()
        return

    conn.sendall("OK".encode())

    # Ask name
    name = conn.recv(1024).decode().strip()
    clients[conn] = name
    moods[name] = "normal"

    # assign random color
    color = "#{:06x}".format(random.randint(0, 0xFFFFFF))
    colors[name] = color

    broadcast(f"SERVER|#1565c0|🟢 {name} joined the chat")

    try:
        while True:
            msg = conn.recv(1024).decode()

            if not msg:
                break

            # User disconnects
            if msg == "/quit":
                break

            # Show online list
            if msg == "/online":
                online_list = ", ".join(clients.values())
                conn.sendall(f"SERVER|#1565c0|Online: {online_list}".encode())
                continue

            # Show all moods
            if msg == "/moods":
                mood_list = ", ".join([f"{u}({m})" for u, m in moods.items()])
                conn.sendall(f"SERVER|#1565c0|Moods: {mood_list}".encode())
                continue

            # Change mood
            if msg.startswith("/mood "):
                new_mood = msg.split(" ", 1)[1].strip()
                moods[name] = new_mood
                broadcast(f"SERVER|#ffff00|🟡 {name} changed mood to: {new_mood}")
                continue

            # typing start
            if msg.startswith("TYPING:"):
                broadcast(msg, sender=conn)
                continue

            # typing stop
            if msg.startswith("STOP_TYPING:"):
                broadcast(msg, sender=conn)
                continue

            # Normal chat message
            broadcast(f"{name}|{colors[name]}|{msg}", sender=conn)

    except:
        pass

    # disconnect
    broadcast(f"SERVER|#c62828|🔴 {name} left the chat")
    conn.close()

    with lock:
        del clients[conn]
        del moods[name]


if __name__ == "__main__":
    SERVER_IP, PORT, SERVER_PASSWORD = ask_server_config(SERVER_IP, PORT, SERVER_PASSWORD)
    print(f"Server running on {SERVER_IP}:{PORT}")

    ensure_tls_material()

    tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls_context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((SERVER_IP, PORT))
    server.listen()

    while True:
        conn, addr = server.accept()
        try:
            secure_conn = tls_context.wrap_socket(conn, server_side=True)
        except ssl.SSLError:
            conn.close()
            continue

        threading.Thread(target=handle_client, args=(secure_conn, addr), daemon=True).start()
