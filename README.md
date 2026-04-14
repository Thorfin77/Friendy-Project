# 🧠 Project Development Note

This project was built using a hybrid approach combining **independent development** and **AI-assisted enhancement**.

* 🔧 I first designed and implemented the **core system myself**, including:

  * Client–server architecture
  * Socket communication
  * TLS/SSL secure connection
  * Multi-threaded server handling

* 🎨 After establishing a solid foundation, I leveraged **AI assistance** to:

  * Improve the **UI/UX design**
  * Enhance visual elements (themes, layout, styling)
  * Add advanced features such as:

    * Typing indicators
    * Mood system
    * Emoji integration
    * Chat interface improvements

This approach allowed me to:

* Focus on **understanding the core logic deeply**
* Then **accelerate development and polish** using AI

> 💡 The goal was not just to build a working app, but to combine **engineering fundamentals + modern tooling** to create a more complete and user-friendly product.




# 💬 Friendy - Secure Chat Application

> A modern client-server chat application with GUI, real-time messaging, and TLS encryption 🔐

---

## 🚀 Overview

**Friendy** is a secure chat application built with Python that allows multiple users to communicate in real-time through a graphical interface.

It features:

* 🔒 Encrypted communication using SSL/TLS
* 💬 Real-time messaging
* 🎨 Modern GUI with themes
* 🧠 Smart UX features (typing indicator, moods, emojis)

---

## 🧱 Architecture

```text
Client (PyQt6 GUI)
        ↓
   SSL/TLS Socket
        ↓
Server (Python socket + threading)
```

* The **client** handles UI and user interaction
* The **server** manages connections, authentication, and message broadcasting

---

## ⚙️ Features

### 💻 Client (GUI - PyQt6)

* 🔐 Secure connection (SSL/TLS)
* 💬 Real-time chat
* 😀 Emoji support
* 📎 File attachment indicator
* 🧠 Typing indicator (live)
* 😊 Mood system (Happy, Sad, Angry, etc.)
* 🎨 Multiple themes:

  * Light
  * Dark
  * Blue
* 👥 Online users list

---

### 🖥️ Server

* 🔑 Password-protected access
* 🔒 TLS encryption with certificate support
* 👥 Multi-client handling (threaded)
* 🎨 Random color assignment per user
* 📡 Broadcast messaging system
* ⚡ Commands:

  * `/online` → show online users
  * `/moods` → show user moods
  * `/mood <value>` → change mood
  * `/quit` → disconnect

---

## 🔐 Security

* Uses **SSL/TLS encryption** for secure communication
* Supports:

  * Custom certificates (`server.crt`, `server.key`)
  * Auto-generation via OpenSSL if not present

⚠️ Note:

> Certificate verification is relaxed for local usage. For production, strict validation is recommended.

---

## 📦 Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/friendy-chat.git
cd friendy-chat
```

---

### 2. Install dependencies

```bash
pip install PyQt6
```

---

### 3. Install OpenSSL (if not installed)

Required for TLS certificate generation.

---

## ▶️ Usage

### 🖥️ Start Server

```bash
python server.py
```

* A GUI will appear to configure:

  * IP address
  * Port
  * Password

---

### 💻 Start Client

```bash
python client.py
```

* Enter:

  * Server IP
  * Port
  * Password
* Choose a username
* Start chatting 🎉

---

## 📁 Project Structure

```text
friendy-chat/
│
├── client.py        # GUI chat client (PyQt6)
├── server.py        # Chat server (socket + TLS)
├── server.crt       # TLS certificate (auto-generated)
├── server.key       # TLS private key (auto-generated)
├── README.md
```

---

## 🧪 Example Workflow

1. Start the server
2. Launch multiple clients
3. Connect using same credentials
4. Chat securely in real-time

---

## ⚠️ Disclaimer

This project is for:

* Educational purposes
* Learning networking and security concepts

Do NOT expose this server publicly without:

* Proper authentication
* Strong encryption setup
* Security hardening

---

## 🚀 Future Improvements

* [ ] File transfer support
* [ ] End-to-end encryption (E2EE)
* [ ] Message persistence (database)
* [ ] User authentication system
* [ ] Web version (frontend + API)
* [ ] Docker deployment

---

## 👨‍💻 Author

* GitHub: your-username

---

## ⭐ Support

If you like this project:

* ⭐ Star the repo
* 🛠 Contribute improvements
* 📢 Share with others

---

## 🔥 Final Note

> Secure communication + clean UI = powerful combination.

---
