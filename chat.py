import socket
import ssl
import threading
import os
import html
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *


def create_friendy_icon(size=64):
    """Create a simple custom diamond-style app icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Soft circular backdrop
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#F0F7FF"))
    painter.drawEllipse(4, 4, size - 8, size - 8)

    # Main diamond body
    c = size / 2
    d = size * 0.28
    diamond = QPolygonF([
        QPointF(c, c - d),
        QPointF(c + d, c),
        QPointF(c, c + d),
        QPointF(c - d, c),
    ])
    painter.setBrush(QColor("#2A8CFF"))
    painter.drawPolygon(diamond)

    # Diamond highlight lines
    pen = QPen(QColor("#BFE2FF"), 2)
    painter.setPen(pen)
    painter.drawLine(QPointF(c, c - d), QPointF(c, c + d))
    painter.drawLine(QPointF(c - d, c), QPointF(c + d, c))

    # Small friendship accent dot
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FF9F43"))
    painter.drawEllipse(int(size * 0.63), int(size * 0.63), int(size * 0.14), int(size * 0.14))

    painter.end()
    return QIcon(pixmap)

# ---------------- LOGIN WINDOW ---------------- #
class LoginWindow(QWidget):
    login_signal = pyqtSignal(str, int, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Friendy - Connect")
        self.setWindowIcon(create_friendy_icon())
        self.resize(350, 200)

        layout = QVBoxLayout()
        self.ip_field = QLineEdit()
        self.ip_field.setPlaceholderText("Server IP")
        layout.addWidget(self.ip_field)

        self.port_field = QLineEdit()
        self.port_field.setPlaceholderText("Port")
        layout.addWidget(self.port_field)

        self.pass_field = QLineEdit()
        self.pass_field.setPlaceholderText("Password")
        self.pass_field.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_field)

        btn = QPushButton("Connect")
        btn.clicked.connect(self.send_login)
        layout.addWidget(btn)

        self.setLayout(layout)

    def send_login(self):
        ip = self.ip_field.text().strip()
        port = self.port_field.text().strip()
        pwd = self.pass_field.text().strip()

        if not ip or not port or not pwd:
            QMessageBox.warning(self, "Error", "Fill all fields")
            return

        try:
            port = int(port)
        except:
            QMessageBox.warning(self, "Error", "Port must be number")
            return

        self.login_signal.emit(ip, port, pwd)
        self.close()

# ---------------- CHAT CLIENT ---------------- #
class ChatClient(QWidget):
    ask_name_signal = pyqtSignal()
    message_signal = pyqtSignal(str)
    typing_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, ip, port, password):
        super().__init__()
        self.server_ip = ip
        self.server_port = port
        self.password = password

        self.sock = None
        self.name = ""
        self.current_mood = "😐"
        self.current_theme = "white"
        self.is_typing = False
        self.messages_history = []  # Store all messages for theme refresh
        self.message_animation = None
        self.user_colors = {}  # Map usernames to unique colors
        self.color_palette = [
            "#FF9AA2", "#FFB7B2", "#FFDAC1", "#E2F0CB", "#B5EAD7",
            "#C7CEEA", "#A0E7E5", "#B4F8C8", "#FBE7C6", "#D4A5A5",
            "#9AD0EC", "#CDB4DB", "#FFC8DD", "#BDE0FE", "#D0F4DE",
        ]
        self.color_index = 0

        # Typing timer
        self.typing_timer = QTimer()
        self.typing_timer.setInterval(1000)
        self.typing_timer.timeout.connect(self.stop_typing)

        # Signals
        self.ask_name_signal.connect(self.ask_name)
        self.message_signal.connect(self.add_message)
        self.typing_signal.connect(self.update_typing_label)  # FIXED: method defined below
        self.error_signal.connect(self.show_error)

        self.initUI()

        threading.Thread(target=self.connect_to_server, daemon=True).start()

    # ---------------- UI ---------------- #
    def initUI(self):
        self.setWindowTitle("Friendy")
        self.setWindowIcon(create_friendy_icon())
        self.resize(560, 680)
        self.setFixedSize(560, 680)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, False)
        self.setObjectName("chatRoot")

        layout = QVBoxLayout()
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.chat_box = QTextEdit()
        self.chat_box.setReadOnly(True)
        self.chat_box.setFrameShape(QFrame.Shape.NoFrame)
        layout.addWidget(self.chat_box, 1)

        self.typing_label = QLabel("")
        self.typing_label.setObjectName("typingLabel")
        layout.addWidget(self.typing_label)

        input_bar = QWidget()
        input_bar.setObjectName("inputBar")
        bottom = QHBoxLayout(input_bar)
        bottom.setContentsMargins(10, 8, 10, 8)
        bottom.setSpacing(8)

        self.attach_btn = QPushButton("+")
        self.attach_btn.setObjectName("iconBtn")
        self.attach_btn.setToolTip("Attachment")
        self.attach_btn.clicked.connect(self.pick_attachment)
        bottom.addWidget(self.attach_btn)

        self.emoji_btn = QPushButton("😀")
        self.emoji_btn.setObjectName("iconBtn")
        self.emoji_btn.setToolTip("Emoji")
        self.emoji_btn.clicked.connect(self.pick_emoji)
        bottom.addWidget(self.emoji_btn)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type message...")
        self.input_field.returnPressed.connect(self.send_msg)
        self.input_field.textChanged.connect(self.user_typing)
        bottom.addWidget(self.input_field, 1)

        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.clicked.connect(self.send_msg)
        bottom.addWidget(self.send_btn)

        self.online_btn = QPushButton("Who's Online")
        self.online_btn.setObjectName("ghostBtn")
        self.online_btn.clicked.connect(self.get_online)
        bottom.addWidget(self.online_btn)

        self.mood_btn = QPushButton(f"Mood {self.current_mood}")
        self.mood_btn.setObjectName("ghostBtn")
        self.mood_btn.clicked.connect(self.select_mood)
        bottom.addWidget(self.mood_btn)

        layout.addWidget(input_bar)

        self.emoji_keyboard = QWidget()
        self.emoji_keyboard.setObjectName("emojiKeyboard")
        emoji_layout = QHBoxLayout(self.emoji_keyboard)
        emoji_layout.setContentsMargins(10, 8, 10, 8)
        emoji_layout.setSpacing(6)
        for emoji in ["😀", "😂", "😊", "😍", "😎", "🤔", "😢", "😡", "👍", "🎉", "🔥", "✅"]:
            emoji_key = QPushButton(emoji)
            emoji_key.setObjectName("emojiKey")
            emoji_key.setFixedWidth(32)
            emoji_key.clicked.connect(lambda _=False, e=emoji: self.insert_emoji(e))
            emoji_layout.addWidget(emoji_key)
        self.emoji_keyboard.setVisible(False)
        layout.addWidget(self.emoji_keyboard)

        # Themes
        theme_row = QHBoxLayout()
        b1 = QPushButton("White")
        b2 = QPushButton("Dark")
        b3 = QPushButton("Blue")
        b1.setObjectName("themeBtn")
        b2.setObjectName("themeBtn")
        b3.setObjectName("themeBtn")
        b1.clicked.connect(lambda: self.set_theme("white"))
        b2.clicked.connect(lambda: self.set_theme("dark"))
        b3.clicked.connect(lambda: self.set_theme("blue"))
        theme_row.addWidget(b1)
        theme_row.addWidget(b2)
        theme_row.addWidget(b3)
        layout.addLayout(theme_row)

        self.setLayout(layout)
        self.set_theme("white")

    # ---------------- THEMES ---------------- #
    def set_theme(self, theme):
        self.current_theme = theme
        if theme == "white":
            self.setStyleSheet("""
                QWidget { background:#E7ECF2; color:#1F2937; }
                #chatRoot {
                    border:8px solid #E7ECF2;
                    border-radius:0px;
                    background:#E7ECF2;
                }
                QTextEdit {
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #F2F5F9, stop:1 #E9EEF5);
                    color:#1F2937;
                    border:none;
                    border-radius:18px;
                    padding:18px;
                    font-size:16px;
                }
                QScrollBar:vertical {
                    background:#D6DEE8;
                    width:16px;
                    margin:2px;
                    border:2px solid #98A7B9;
                    border-radius:2px;
                }
                QScrollBar::handle:vertical {
                    background:#7E9AB7;
                    min-height:28px;
                    border:2px solid #5E7690;
                    border-radius:2px;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    background:#B9C8D8;
                    height:14px;
                    border:2px solid #8FA1B4;
                    border-radius:1px;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:#D6DEE8; }
                QScrollBar:horizontal {
                    background:#D6DEE8;
                    height:16px;
                    margin:2px;
                    border:2px solid #98A7B9;
                    border-radius:2px;
                }
                QScrollBar::handle:horizontal {
                    background:#7E9AB7;
                    min-width:28px;
                    border:2px solid #5E7690;
                    border-radius:2px;
                }
                QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                    background:#B9C8D8;
                    width:14px;
                    border:2px solid #8FA1B4;
                    border-radius:1px;
                }
                QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background:#D6DEE8; }
                #typingLabel { color:#6B7280; font-size:12px; font-weight:500; padding:2px 8px; }
                #inputBar { background:#EEF2F7; border:none; border-radius:16px; }
                #emojiKeyboard { background:#EEF2F7; border:none; border-radius:14px; }
                #emojiKey { background:#DEE6F0; color:#334155; border-radius:8px; padding:4px 0; font-size:15px; }
                QLineEdit { background:#EEF2F7; color:#1F2937; padding:11px 14px; border-radius:12px; border:none; font-size:16px; }
                QPushButton { border:none; padding:8px 12px; border-radius:10px; font-weight:600; }
                #iconBtn { background:#DEE6F0; color:#4B5563; min-width:34px; }
                #sendBtn { background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #2A8CFF, stop:1 #1D6EFF); color:#FFFFFF; }
                #ghostBtn { background:#E4EBF3; color:#334155; }
                #themeBtn { background:#DCE5F0; color:#2B3A4E; }
            """)
        elif theme == "dark":
            self.setStyleSheet("""
                QWidget { background:#2B2D31; color:#E5E7EB; }
                #chatRoot {
                    border:8px solid #2B2D31;
                    border-radius:0px;
                    background:#2B2D31;
                }
                QTextEdit {
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #31343A, stop:1 #2A2D33);
                    color:#E5E7EB;
                    border:none;
                    border-radius:18px;
                    padding:18px;
                    font-size:16px;
                }
                QScrollBar:vertical {
                    background:#2A2F35;
                    width:16px;
                    margin:2px;
                    border:2px solid #434A55;
                    border-radius:2px;
                }
                QScrollBar::handle:vertical {
                    background:#7E8EA1;
                    min-height:28px;
                    border:2px solid #5F6B7B;
                    border-radius:2px;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    background:#3B4450;
                    height:14px;
                    border:2px solid #505A67;
                    border-radius:1px;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:#2A2F35; }
                QScrollBar:horizontal {
                    background:#2A2F35;
                    height:16px;
                    margin:2px;
                    border:2px solid #434A55;
                    border-radius:2px;
                }
                QScrollBar::handle:horizontal {
                    background:#7E8EA1;
                    min-width:28px;
                    border:2px solid #5F6B7B;
                    border-radius:2px;
                }
                QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                    background:#3B4450;
                    width:14px;
                    border:2px solid #505A67;
                    border-radius:1px;
                }
                QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background:#2A2F35; }
                #typingLabel { color:#AAB2C0; font-size:12px; font-weight:500; padding:2px 8px; }
                #inputBar { background:#23272D; border:none; border-radius:16px; }
                #emojiKeyboard { background:#23272D; border:none; border-radius:14px; }
                #emojiKey { background:#363D47; color:#E5E7EB; border-radius:8px; padding:4px 0; font-size:15px; }
                QLineEdit { background:#1F2328; color:#E5E7EB; padding:11px 14px; border-radius:12px; border:none; font-size:16px; }
                QPushButton { border:none; padding:8px 12px; border-radius:10px; font-weight:600; }
                #iconBtn { background:#363D47; color:#D0D7E2; min-width:34px; }
                #sendBtn { background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #4F73E8, stop:1 #3A5FDB); color:#FFFFFF; }
                #ghostBtn { background:#343B46; color:#D3DAE7; }
                #themeBtn { background:#323842; color:#D3DAE7; }
            """)
        elif theme == "blue":
            self.setStyleSheet("""
                QWidget { background:#1E3A63; color:#E8F1FF; }
                #chatRoot {
                    border:8px solid #1E3A63;
                    border-radius:0px;
                    background:#1E3A63;
                }
                QTextEdit {
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #2A4B75, stop:1 #1F3A5C);
                    color:#E8F1FF;
                    border:1px solid #3A5E88;
                    border-radius:16px;
                    padding:14px;
                    font-size:16px;
                }
                QScrollBar:vertical {
                    background:#284469;
                    width:16px;
                    margin:2px;
                    border:2px solid #3E608B;
                    border-radius:2px;
                }
                QScrollBar::handle:vertical {
                    background:#78A7D9;
                    min-height:28px;
                    border:2px solid #5686BA;
                    border-radius:2px;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    background:#34547D;
                    height:14px;
                    border:2px solid #466A97;
                    border-radius:1px;
                }
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:#284469; }
                QScrollBar:horizontal {
                    background:#284469;
                    height:16px;
                    margin:2px;
                    border:2px solid #3E608B;
                    border-radius:2px;
                }
                QScrollBar::handle:horizontal {
                    background:#78A7D9;
                    min-width:28px;
                    border:2px solid #5686BA;
                    border-radius:2px;
                }
                QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                    background:#34547D;
                    width:14px;
                    border:2px solid #466A97;
                    border-radius:1px;
                }
                QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background:#284469; }
                #typingLabel { color:#BFD6F4; font-size:12px; font-weight:600; padding:2px 6px; }
                #inputBar { background:#24446E; border:1px solid #3E6290; border-radius:16px; }
                #emojiKeyboard { background:#24446E; border:1px solid #3E6290; border-radius:14px; }
                #emojiKey { background:#315682; color:#E7F1FF; border-radius:8px; padding:4px 0; font-size:15px; }
                QLineEdit { background:#1E3A5D; color:#EAF2FF; padding:10px 12px; border-radius:12px; border:1px solid #436A98; font-size:16px; }
                QPushButton { border:none; padding:8px 12px; border-radius:10px; font-weight:600; }
                #iconBtn { background:#315682; color:#E7F1FF; min-width:34px; }
                #sendBtn { background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #70A5FF, stop:1 #4E89F0); color:#FFFFFF; }
                #ghostBtn { background:#315682; color:#E7F1FF; }
                #themeBtn { background:#2E537F; color:#E7F1FF; }
            """)
        # Rebuild chat display with new theme colors
        self.rebuild_chat_display()

    def animate_message_entry(self):
        effect = self.chat_box.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect):
            effect = QGraphicsOpacityEffect(self.chat_box)
            self.chat_box.setGraphicsEffect(effect)

        effect.setOpacity(0.84)
        self.message_animation = QPropertyAnimation(effect, b"opacity", self)
        self.message_animation.setDuration(180)
        self.message_animation.setStartValue(0.84)
        self.message_animation.setEndValue(1.0)
        self.message_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.message_animation.start()

    # ---------------- MOOD ---------------- #
    def select_mood(self):
        moods = {"😊 Happy": "😊","😐 Neutral": "😐","😡 Angry": "😡","😔 Sad": "😔","🤯 Stress": "🤯"}
        item, ok = QInputDialog.getItem(self, "Select Mood", "Choose your mood:", list(moods.keys()), 0, False)
        if ok and item:
            self.current_mood = moods[item]
            self.mood_btn.setText(f"Mood {self.current_mood}")
            try:
                self.sock.sendall(f"/mood {self.current_mood}".encode())
            except: pass

    # ---------------- TYPING ---------------- #
    def user_typing(self):
        if not self.sock: return
        if not self.is_typing:
            self.is_typing = True
            try: self.sock.sendall(f"TYPING:{self.name}".encode())
            except: pass
        self.typing_timer.start()

    def stop_typing(self):
        self.typing_timer.stop()
        if self.is_typing:
            try: self.sock.sendall(f"STOP_TYPING:{self.name}".encode())
            except: pass
        self.is_typing = False

    # ---------------- CONNECT ---------------- #
    def connect_to_server(self):
        try:
            raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            context = ssl.create_default_context()
            cert_path = os.path.join(os.path.dirname(__file__), "server.crt")
            context.check_hostname = False

            if os.path.exists(cert_path):
                context.verify_mode = ssl.CERT_REQUIRED
                context.load_verify_locations(cert_path)
            else:
                # Allow encrypted transport even when local cert pinning is unavailable.
                context.verify_mode = ssl.CERT_NONE

            self.sock = context.wrap_socket(raw_sock, server_hostname=self.server_ip)
            self.sock.connect((self.server_ip, self.server_port))
            server_msg = self.sock.recv(1024).decode()
            if server_msg != "PASSWORD:": self.error_signal.emit("Server error"); return
            self.sock.sendall(self.password.encode())
            res = self.sock.recv(1024).decode()
            if res != "OK": self.error_signal.emit("Wrong password"); return
            self.ask_name_signal.emit()
            threading.Thread(target=self.receive_loop, daemon=True).start()
        except Exception as e:
            self.error_signal.emit(f"Connection failed: {e}")

    # ---------------- ASK NAME ---------------- #
    def ask_name(self):
        name, ok = QInputDialog.getText(self, "Username", "Enter your username:")
        if not ok or not name.strip(): name = "User"
        self.name = name
        try: self.sock.sendall(self.name.encode())
        except: pass

    # ---------------- RECEIVE ---------------- #
    def receive_loop(self):
        while True:
            try:
                msg = self.sock.recv(1024).decode()
                if not msg: break
                if msg.startswith("TYPING:"):
                    user = msg.split(":",1)[1]
                    self.typing_signal.emit(f"📝 {user} is typing...")
                    continue
                if msg.startswith("STOP_TYPING:"):
                    self.typing_signal.emit("")
                    continue
                self.message_signal.emit(msg)
            except: break

    # ---------------- TYPING LABEL UPDATE ---------------- #
    def update_typing_label(self, text):
        self.typing_label.setText(text)

    # ---------------- SEND MESSAGE ---------------- #
    def send_msg(self):
        msg = self.input_field.text().strip()
        if not msg: return
        try:
            self.sock.sendall(f"{self.current_mood}|{msg}".encode())
            own_name = self.name if self.name else "You"
            safe_name = html.escape(own_name)
            safe_msg = html.escape(msg)
            user_color = self.get_user_color(safe_name)
            display_color = self._adjust_color_for_theme(user_color)
            self._append_bubble(safe_name, safe_msg, self.current_mood, user_color, display_color, True, False)
        except: self.error_signal.emit("Failed to send message")
        self.input_field.clear()

    # ---------------- INPUT ACTIONS ---------------- #
    def pick_emoji(self):
        self.emoji_keyboard.setVisible(not self.emoji_keyboard.isVisible())

    def insert_emoji(self, emoji):
        self.input_field.setText(f"{self.input_field.text()}{emoji}")
        self.input_field.setFocus()

    def pick_attachment(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select file")
        if not file_path:
            return

        file_name = os.path.basename(file_path)
        self.input_field.setText(f"📎 {file_name}")
        self.send_msg()

    # ---------------- USER COLOR ASSIGNMENT ---------------- #
    def get_user_color(self, username):
        """Get or assign a unique color for a user."""
        if username not in self.user_colors:
            self.user_colors[username] = self.color_palette[self.color_index % len(self.color_palette)]
            self.color_index += 1
        return self.user_colors[username]

    # ---------------- ONLINE ---------------- #
    def get_online(self):
        try: self.sock.sendall("/online".encode())
        except: self.error_signal.emit("Failed to request online list")

    # ---------------- ADD MESSAGE ---------------- #
    def add_message(self, msg):
        parts = msg.split("|")
        if len(parts) == 3:
            name, color, text = parts
            mood = ""
        elif len(parts) == 4:
            name, color, mood, text = parts
        else:
            self._append_system_message(msg)
            return

        text = text.strip()
        mood = mood.strip()

        safe_name = html.escape(name)
        safe_text = html.escape(text)
        normalized_sender = name.strip().lower()
        normalized_me = self.name.strip().lower() if self.name else ""
        is_me = bool(
            normalized_sender == "you"
            or (normalized_me and normalized_sender == normalized_me)
        )
        is_system = name.upper() == "SERVER"
        
        # Use unique color for each user
        user_color = self.get_user_color(safe_name)
        display_color = self._adjust_color_for_theme(user_color)
        
        self._append_bubble(safe_name, safe_text, mood, user_color, display_color, is_me, is_system)

    def _append_bubble(self, safe_name, safe_text, mood, user_color, display_color, is_me, is_system):
        show_meta = True
        if is_me and self.messages_history:
            prev = self.messages_history[-1]
            if prev.get("type") == "bubble" and prev.get("is_me") and not prev.get("is_system"):
                show_meta = False

        # Store message in history
        self.messages_history.append({
            "type": "bubble",
            "safe_name": safe_name,
            "safe_text": safe_text,
            "mood": mood,
            "user_color": user_color,
            "display_color": display_color,
            "is_me": is_me,
            "is_system": is_system,
            "show_meta": show_meta,
        })
        self._render_bubble(safe_name, safe_text, mood, user_color, display_color, is_me, is_system, show_meta)

    def _render_bubble(self, safe_name, safe_text, mood, user_color, display_color, is_me, is_system, show_meta=True):
        palette = self._message_palette()
        message = safe_text.replace("\n", "<br>")

        if is_system:
            self._render_system_message(message)
            return

        bubble_bg = palette["me_bg"] if is_me else palette["other_bg"]
        bubble_text = palette["me_text"] if is_me else palette["other_text"]
        meta_color = palette["meta_text"]
        border_radius = "18px 18px 6px 18px" if is_me else "18px 18px 18px 6px"
        # Stable alignment in QTextEdit: me on right, others on left.
        row_align = "right" if is_me else "left"
        meta_align = "right" if is_me else "left"
        own_label = html.escape(self.name) if self.name else "You"
        sender_label = own_label if is_me else safe_name
        safe_mood = html.escape(mood) if mood else ""
        mood_prefix = f"{safe_mood} " if safe_mood else ""
        mood_html = f"<span style='color:{meta_color};'>{mood_prefix}</span>" if mood_prefix else ""
        name_html = f"<span style='color:{display_color};'>{sender_label}</span>"
        bubble_shadow = "0 3px 10px rgba(37, 99, 235, 0.22)" if is_me else "0 2px 6px rgba(17, 24, 39, 0.14)"
        if show_meta:
            own_meta = f"{mood_html}{name_html}" if is_me else f"{mood_html}{name_html}"
            meta_html = (
                f"<div style='color:{meta_color}; font-size:12px; font-weight:600; opacity:0.72; "
                f"margin:0 6px 4px 6px; text-align:{meta_align};'>{own_meta}</div>"
            )
        else:
            meta_html = ""
        message_prefix = f"{safe_mood} " if (is_me and safe_mood and not show_meta) else ""
        display_message = f"{message_prefix}{message}"

        bubble_html = f"""
        <table width='100%' cellspacing='0' cellpadding='0' style='margin:10px 0;'>
            <tr>
                <td align='{row_align}' style='padding:0 16px;'>
                    <div style='display:inline-block; max-width:60%; min-width:80px;'>
                        {meta_html}
                        <div style='background:transparent; color:{bubble_text}; border-radius:{border_radius}; padding:4px 2px; font-size:15px; line-height:1.5; white-space:pre-wrap; word-wrap:break-word; overflow-wrap:anywhere; box-shadow:none;'>
                            {display_message}
                        </div>
                    </div>
                </td>
            </tr>
        </table>
        """

        cursor = self.chat_box.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertHtml(bubble_html)
        cursor.insertBlock()
        self.chat_box.setTextCursor(cursor)
        self.chat_box.ensureCursorVisible()
        self.animate_message_entry()

    def _append_system_message(self, text):
        # Store message in history
        self.messages_history.append({
            "type": "system",
            "text": text,
        })
        self._render_system_message(text)


    def _render_system_message(self, text):
        palette = self._message_palette()
        safe_text = text.replace("\n", "<br>")
        info_html = f"""
        <table width='100%' cellspacing='0' cellpadding='0' style='margin:12px 0;'>
            <tr>
                <td align='center'>
                    <div style='display:inline-block; background:{palette["system_bg"]}; color:{palette["system_text"]};
                                border:none; border-radius:12px; padding:8px 14px; font-size:13px;
                                box-shadow: 0 1px 4px rgba(0,0,0,0.06);'>
                        {safe_text}
                    </div>
                </td>
            </tr>
        </table>
        """
        cursor = self.chat_box.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertHtml(info_html)
        cursor.insertBlock()
        self.chat_box.setTextCursor(cursor)
        self.chat_box.ensureCursorVisible()

    def _message_palette(self):
        if self.current_theme == "dark":
            return {
                # Dark theme Messenger-style bubbles
                "me_bg": "#2E6DF0",
                "me_text": "#FFFFFF",
                "other_bg": "#3A3F46",
                "other_text": "#F1F4F8",
                "meta_text": "#ABB4C1",
                "system_bg": "#40444B",
                "system_text": "#99AAB5",
                "system_border": "#202225",
            }
        if self.current_theme == "blue":
            return {
                # Blue theme Messenger-style bubbles
                "me_bg": "#3F7CF2",
                "me_text": "#FFFFFF",
                "other_bg": "#3A5576",
                "other_text": "#EAF1FC",
                "meta_text": "#BFD2EE",
                "system_bg": "#40444B",
                "system_text": "#99AAB5",
                "system_border": "#202225",
            }
        return {
            # Light theme Messenger-style bubbles
            "me_bg": "#2563EB",
            "me_text": "#111827",
            "other_bg": "#E8EDF3",
            "other_text": "#1F2937",
            "meta_text": "#667485",
            "system_bg": "#F8F9FA",
            "system_text": "#72767D",
            "system_border": "#ECEFF1",
        }

    def rebuild_chat_display(self):
        """Clear and rebuild the chat display with current theme colors."""
        self.chat_box.clear()
        prev_was_me = False
        for msg in self.messages_history:
            if msg["type"] == "bubble":
                display_color = self._adjust_color_for_theme(msg["user_color"])
                show_meta = msg.get("show_meta")
                if show_meta is None:
                    show_meta = not (msg["is_me"] and prev_was_me)
                self._render_bubble(
                    msg["safe_name"],
                    msg["safe_text"],
                    msg["mood"],
                    msg["user_color"],
                    display_color,
                    msg["is_me"],
                    msg["is_system"],
                    show_meta,
                )
                prev_was_me = bool(msg["is_me"] and not msg["is_system"])
            elif msg["type"] == "system":
                self._render_system_message(msg["text"])
                prev_was_me = False

    def _adjust_color_for_theme(self, color):
        qcolor = QColor(color)
        if not qcolor.isValid():
            return "#222222"

        # Keep usernames readable across light and dark bubble backgrounds.
        luminance = (0.299 * qcolor.redF()) + (0.587 * qcolor.greenF()) + (0.114 * qcolor.blueF())
        if self.current_theme in ("dark", "blue") and luminance < 0.40:
            return qcolor.lighter(220).name()
        if luminance > 0.55:
            return qcolor.darker(220).name()
        return qcolor.name()

    # ---------------- ERROR ---------------- #
    def show_error(self, err): QMessageBox.critical(self, "Error", err)

    # ---------------- CLOSE ---------------- #
    def closeEvent(self, e):
        try: self.sock.sendall("/quit".encode()); self.sock.close()
        except: pass
        e.accept()

# ---------------- RUN ---------------- #
if __name__ == "__main__":
    app = QApplication([])
    app.setWindowIcon(create_friendy_icon())
    login = LoginWindow()
    login.show()
    def start_client(ip, port, pw):
        client = ChatClient(ip, port, pw)
        client.show()
    login.login_signal.connect(start_client)
    app.exec()
