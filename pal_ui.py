import customtkinter as ctk
from tkinter import END, PhotoImage, messagebox
import requests, threading, time, os, json
from gtts import gTTS
import hashlib, secrets, hmac
import traceback
from pathlib import Path
from PIL import Image

from pal_settings import load_settings

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5"
HISTORY_FILE = "pal_chat_history.json"
USERS_FILE = "pal_users.json"
SESSION_FILE = "pal_session.json"
SYSTEM_PROMPT = ("You are Pal, a friendly, intelligent, supportive female AI companion. "
 "Reply in the same language the user uses (English, isiXhosa, Swahili, etc.). "
 "Helpful with STEM, coding, math, writing, and life advice. Keep replies warm and concise.")

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ---------- LOCAL PROFILE HELPERS (hashed, never plain text) ----------
def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200000).hex()

def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE) as f: return json.load(f)
        except Exception: return {}
    return {}

def save_users(u):
    with open(USERS_FILE, "w") as f: json.dump(u, f)

def load_session():
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE) as f: return json.load(f)
        except Exception: return None
    return None

def save_session(name):
    with open(SESSION_FILE, "w") as f: json.dump({"user": name}, f)

def clear_session():
    if os.path.exists(SESSION_FILE): os.remove(SESSION_FILE)

class PalApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pal — AI Companion")
        self.geometry("860x680"); self.minsize(680, 560)
        self.configure(fg_color="#0f172a")
        try:
            self._branding_images = []
            self._icon_photo = None
            settings, _ = load_settings()
            self.logo_path = self._resolve_logo_path(settings.get("logo_path", ""))
            self._set_window_icon()
            self.chat_history = [{"role": "system", "content": SYSTEM_PROMPT}]
            self.is_thinking = False; self._pulse = None; self._chat_visible = False
            self.username = None; self.auth_mode = "signin"
            self._build_auth(); self._build_welcome(); self._build_chat()
            self.ping_ollama()
            self._show_auth(allow_auto_login=True)
        except Exception:
            # DEBUG-TRACEBACK (remove once confirmed)
            traceback.print_exc()
            raise

    def _resolve_logo_path(self, logo_path):
        if not isinstance(logo_path, str) or not logo_path.strip():
            return None
        path = Path(logo_path.strip()).expanduser()
        if not path.is_absolute():
            path = Path(__file__).resolve().parent / path
        return path

    def _set_window_icon(self):
        app_dir = Path(__file__).resolve().parent
        ico_path = app_dir / "assets" / "branding" / "pal.ico"
        png_path = app_dir / "assets" / "branding" / "pal_app_icon_256.png"
        try:
            if os.name == "nt":
                self.iconbitmap(str(ico_path))
                return
        except Exception:
            pass
        try:
            self._icon_photo = PhotoImage(file=str(png_path))
            self.iconphoto(True, self._icon_photo)
        except Exception:
            pass

    def _load_wordmark_image(self, height):
        if self.logo_path is None or not self.logo_path.is_file():
            return None
        try:
            source = Image.open(self.logo_path)
            width = round(source.width * height / source.height)
            image = ctk.CTkImage(
                light_image=source,
                dark_image=source,
                size=(width, height),
            )
            self._branding_images.append(image)
            return image
        except Exception:
            return None

    def _wordmark_label(self, parent, height, fallback_size):
        image = self._load_wordmark_image(height)
        if image is not None:
            label = ctk.CTkLabel(parent, image=image, text="")
            label.pack()
            return label
        label = ctk.CTkLabel(
            parent,
            text="Pal.",
            font=ctk.CTkFont(size=fallback_size, weight="bold"),
        )
        label.pack()
        return label

    def _frame_bg(self):
        return "#0f172a" if ctk.get_appearance_mode() == "Dark" else "#f1f5f9"

    # ---------- ORB ----------
    def _draw_orb(self, canvas, size=130):
        canvas.delete("all"); c = size / 2 + 5
        layers = [(size, "#0b1220"), (size*0.78, "#1e3a8a"), (size*0.58, "#2563eb"),
                  (size*0.40, "#38bdf8"), (size*0.24, "#a5f3fc"), (size*0.12, "#ffffff")]
        for d, col in layers:
            r = d/2; canvas.create_oval(c-r, c-r, c+r, c+r, fill=col, outline="")

    # ---------- AUTH SCREEN ----------
    def _build_auth(self):
        self.auth = ctk.CTkFrame(self, fg_color="transparent")
        auth_center = ctk.CTkFrame(self.auth, fg_color="transparent")
        auth_center.pack(fill="both", expand=True)
        auth_center.grid_rowconfigure(0, weight=1)
        auth_center.grid_rowconfigure(2, weight=1)
        auth_center.grid_columnconfigure(0, weight=1)
        auth_center.grid_columnconfigure(2, weight=1)
        card = ctk.CTkFrame(auth_center, fg_color="#1e293b", corner_radius=20, width=360, height=530)
        card.pack_propagate(False)
        card.grid(row=1, column=1)
        ctk.CTkLabel(card, text="Welcome to Pal.", font=ctk.CTkFont(size=30, weight="bold")).pack(pady=(28, 2))
        ctk.CTkLabel(card, text="Your local AI companion", text_color="#94a3b8",
                     font=ctk.CTkFont(size=13)).pack(pady=(0, 18))
        self.auth_title = ctk.CTkLabel(card, text="Sign In", font=ctk.CTkFont(size=18, weight="bold"))
        self.auth_title.pack(pady=(0, 14))
        self.u_entry = ctk.CTkEntry(card, placeholder_text="Username", width=280, height=44)
        self.u_entry.pack(pady=6)
        self.p_entry = ctk.CTkEntry(card, placeholder_text="Password", show="*", width=280, height=44)
        self.p_entry.pack(pady=6)
        self.p2_entry = ctk.CTkEntry(card, placeholder_text="Confirm password", show="*", width=280, height=44)
        # p2 hidden by default (sign-in mode)
        self.remember = ctk.CTkCheckBox(card, text="Remember me on this device",
                                        font=ctk.CTkFont(size=12))
        self.remember.pack(pady=(10, 4))
        self.err = ctk.CTkLabel(card, text="", text_color="#f87171",
                                font=ctk.CTkFont(size=12), wraplength=300)
        self.err.pack(pady=(2, 4))
        self.submit = ctk.CTkButton(card, text="Sign In", width=280, height=44,
                                    corner_radius=10, command=self._do_auth)
        self.submit.pack(pady=(4, 10))
        self.toggle = ctk.CTkButton(card, text="Don't have an account? Sign Up", width=280,
                                    fg_color="transparent", hover_color="#334155",
                                    text_color="#38bdf8", font=ctk.CTkFont(size=12),
                                    command=self._switch_mode)
        self.toggle.pack()

    def _switch_mode(self):
        self.auth_mode = "signup" if self.auth_mode == "signin" else "signin"
        if self.auth_mode == "signup":
            self.auth_title.configure(text="Create Account")
            self.submit.configure(text="Sign Up")
            self.toggle.configure(text="Already have an account? Sign In")
            self.p2_entry.pack(pady=6, before=self.remember)
        else:
            self.auth_title.configure(text="Sign In")
            self.submit.configure(text="Sign In")
            self.toggle.configure(text="Don't have an account? Sign Up")
            self.p2_entry.pack_forget()
        self.err.configure(text="")

    def _do_auth(self):
        u = self.u_entry.get().strip()
        p = self.p_entry.get()
        self.err.configure(text="")
        if not u or not p:
            self.err.configure(text="Please fill in all fields."); return
        users = load_users()
        if self.auth_mode == "signup":
            if len(p) < 4:
                self.err.configure(text="Password must be at least 4 characters."); return
            if p != self.p2_entry.get():
                self.err.configure(text="Passwords do not match."); return
            if u in users:
                self.err.configure(text="That username already exists."); return
            salt = secrets.token_hex(16)
            users[u] = {"salt": salt, "hash": hash_pw(p, salt), "created": int(time.time())}
            save_users(users)
            self._login(u)
        else:
            rec = users.get(u)
            if not rec:
                self.err.configure(text="No account with that username."); return
            if not hmac.compare_digest(hash_pw(p, rec["salt"]), rec["hash"]):
                self.err.configure(text="Incorrect password."); return
            self._login(u)

    def _login(self, name):
        self.username = name
        self.auth.pack_forget()
        self._show_welcome()
        if self.remember.isChecked(): save_session(name)
        else: clear_session()
        # personalize greeting + reload this user's history
        self._refresh_greeting()
        self.load_history()

    def sign_out(self):
        clear_session(); self.username = None
        self._show_chat = False; self._chat_visible = False
        self.chat.pack_forget(); self.welcome.pack_forget()
        self._show_auth()
        self.u_entry.delete(0, END); self.p_entry.delete(0, END); self.p2_entry.delete(0, END)
        self.err.configure(text="")

    def _show_auth(self, allow_auto_login=False):
        if allow_auto_login:
            sess = load_session()
            if sess and sess.get("user") in load_users():
                self._login(sess["user"])
                return
        self.welcome.pack_forget(); self.chat.pack_forget()
        self.auth.pack(fill="both", expand=True)
        self._chat_visible = False

    # ---------- WELCOME SCREEN ----------
    def _build_welcome(self):
        self.welcome = ctk.CTkFrame(self, fg_color="transparent")
        self.welcome.grid_rowconfigure(0, weight=1)
        self.welcome.grid_rowconfigure(2, weight=1)
        self.welcome.grid_columnconfigure(0, weight=1)
        self.welcome.grid_columnconfigure(2, weight=1)
        welcome_center = ctk.CTkFrame(self.welcome, fg_color="transparent")
        welcome_center.grid(row=1, column=1)
        self._wordmark_label(welcome_center, 72, 30)
        self.orb = ctk.CTkCanvas(welcome_center, width=150, height=150,
                                 highlightthickness=0, bg=self._frame_bg())
        self._draw_orb(self.orb, 130); self.orb.pack(pady=(0, 18))
        self.greet_label = ctk.CTkLabel(welcome_center, text="Good evening",
                                        font=ctk.CTkFont(size=30, weight="bold"))
        self.greet_label.pack()
        ctk.CTkLabel(welcome_center, text="How can I help you today?",
                     font=ctk.CTkFont(size=15), text_color="#94a3b8").pack(pady=(4, 22))
        grid = ctk.CTkFrame(welcome_center, fg_color="transparent"); grid.pack()
        for i, s in enumerate(["Play a song", "Recommend a book", "Write a poem", "Help me code"]):
            ctk.CTkButton(grid, text=s, width=170, height=44, corner_radius=12,
                          fg_color="#1e293b", hover_color="#334155", text_color="#e2e8f0",
                          font=ctk.CTkFont(size=13),
                          command=lambda t=s: self.send_message(t)).grid(row=i//2, column=i%2, padx=8, pady=8)
        ctk.CTkLabel(welcome_center, text="I live on your machine — your conversations stay yours.",
                     font=ctk.CTkFont(size=11), text_color="#64748b").pack(pady=(20, 0))

    def _refresh_greeting(self):
        h = time.localtime().tm_hour
        g = "Good morning" if h < 12 else ("Good afternoon" if h < 18 else "Good evening")
        if self.username: g += f", {self.username}"
        self.greet_label.configure(text=g)

    # ---------- CHAT SCREEN ----------
    def _build_chat(self):
        self.chat = ctk.CTkFrame(self, fg_color="transparent")
        top = ctk.CTkFrame(self.chat, fg_color="transparent"); top.pack(fill="x", padx=18, pady=(14, 6))
        wordmark = self._load_wordmark_image(36)
        if wordmark is not None:
            ctk.CTkLabel(top, image=wordmark, text="").pack(side="left")
        else:
            ctk.CTkLabel(top, text="Pal.", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
        self.dot = ctk.CTkCanvas(top, width=14, height=14, highlightthickness=0, bg=self._frame_bg())
        self.dotc = self.dot.create_oval(3, 3, 11, 11, fill="#6b7280"); self.dot.pack(side="left", padx=6)
        self.stat = ctk.CTkLabel(top, text="Ollama offline", text_color="#94a3b8",
                                 font=ctk.CTkFont(size=11)); self.stat.pack(side="left")
        ctk.CTkButton(top, text="Sign out", width=80, height=28, fg_color="#1e293b",
                      hover_color="#334155", command=self.sign_out).pack(side="right", padx=(6, 0))
        ctk.CTkButton(top, text="Clear chat", width=90, height=28, fg_color="#1e293b",
                      hover_color="#334155", command=self.clear_chat).pack(side="right", padx=(6, 0))
        ctk.CTkButton(top, text="Switch theme", width=110, height=28, fg_color="#1e293b",
                      hover_color="#334155", command=self.toggle_theme).pack(side="right")
        inp = ctk.CTkFrame(self.chat, fg_color="transparent"); inp.pack(side="bottom", fill="x", padx=18, pady=(8, 16))
        self.entry = ctk.CTkEntry(inp, placeholder_text="Type your message here...",
                                  height=46, font=ctk.CTkFont(size=13))
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Return>", lambda e: self.send_message(self.entry.get()))
        self.send = ctk.CTkButton(inp, text="Send", width=90, height=46,
                                  command=lambda: self.send_message(self.entry.get()))
        self.send.pack(side="right")
        self.box = ctk.CTkTextbox(self.chat, font=ctk.CTkFont(size=13), wrap="word")
        self.box.pack(fill="both", expand=True, padx=18); self.box.configure(state="disabled")

    def _show_welcome(self):
        self.auth.pack_forget(); self.chat.pack_forget()
        self.welcome.pack(fill="both", expand=True)
        self._chat_visible = False
    def _show_chat(self):
        if self._chat_visible: return
        self.auth.pack_forget(); self.welcome.pack_forget()
        self.chat.pack(fill="both", expand=True)
        self._chat_visible = True

    # ---------- LOGIC (unchanged) ----------
    def _append(self, who, msg, color):
        self.box.configure(state="normal")
        self.box.insert(END, f"{who}\n", ("h",)); self.box.insert(END, f"{msg}\n\n")
        self.box.tag_config("h", foreground=color, font=ctk.CTkFont(size=12, weight="bold"))
        self.box.see(END); self.box.configure(state="disabled")

    def send_message(self, txt):
        txt = (txt or "").strip()
        if not txt or self.is_thinking: return
        self._show_chat()
        self._append("You", txt, "#38bdf8")
        self.chat_history.append({"role": "user", "content": txt}); self.save_history()
        self.entry.delete(0, END)
        self.is_thinking = True; self.update_status("thinking")
        threading.Thread(target=self.ai_worker, daemon=True).start()

    def ai_worker(self):
        try:
            r = requests.post(OLLAMA_URL, json={"model": MODEL_NAME,
                              "messages": self.chat_history, "stream": False}, timeout=300)
            r.raise_for_status(); ans = r.json()["message"]["content"]
            self.chat_history.append({"role": "assistant", "content": ans}); self.save_history()
            self.after(0, self._append, "Pal", ans, "#a78bfa")
            self.after(0, self.update_status, "connected"); self.speak(ans)
        except requests.exceptions.ConnectionError:
            self.after(0, self.update_status, "offline")
            self.after(0, self._append, "System", "Ollama is not running. Open the Ollama app (🦙).", "#f59e0b")
        except Exception as e:
            self.after(0, self.update_status, "offline")
            self.after(0, self._append, "System", f"Error: {e}", "#f59e0b")
        finally:
            self.is_thinking = False

    def speak(self, text):
        try:
            lang = 'en'; tl = text.lower()
            if any(w in tl for w in ["molo","unjani","enkosi","ndiyabulela","kunjani","sawubona","habari","jambo","asante","karibu"]): lang='sw'
            elif any('\u4e00'<=ch<='\u9fff' for ch in text): lang='zh-cn'
            gTTS(text=text, lang=lang, slow=False).save("pal_voice.mp3")
            time.sleep(0.6); os.system('start pal_voice.mp3')
        except Exception as e: print("voice:", e)

    def update_status(self, state):
        if self._pulse: self.after_cancel(self._pulse); self._pulse = None
        if state == "offline": self.dot.itemconfig(self.dotc, fill="#6b7280"); self.stat.configure(text="Ollama offline")
        elif state == "connected": self.dot.itemconfig(self.dotc, fill="#22c55e"); self.stat.configure(text="Connected")
        elif state == "thinking":
            self.stat.configure(text="Pal is thinking…")
            def pulse(t=0):
                self.dot.itemconfig(self.dotc, fill="#38bdf8" if t%2==0 else "#a855f7")
                self._pulse = self.after(350, pulse, t+1)
            pulse()

    def ping_ollama(self):
        def check():
            try:
                requests.get("http://localhost:11434/api/tags", timeout=2)
                if not self.is_thinking: self.after(0, self.update_status, "connected")
            except Exception:
                if not self.is_thinking: self.after(0, self.update_status, "offline")
            self.after(6000, check)
        check()

    def toggle_theme(self):
        ctk.set_appearance_mode("light" if ctk.get_appearance_mode()=="Dark" else "dark")
    def clear_chat(self):
        if messagebox.askyesno("Clear", "Delete all history?"):
            self.box.configure(state="normal"); self.box.delete("1.0", END); self.box.configure(state="disabled")
            self.chat_history = [{"role":"system","content":SYSTEM_PROMPT}]; self.save_history()
            self._show_welcome()

    def save_history(self):
        try:
            with open(HISTORY_FILE,"w") as f: json.dump(self.chat_history[1:], f)
        except Exception as e: print("save:", e)
    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE) as f: saved = json.load(f)
                if saved:
                    self._show_chat()
                    for m in saved:
                        if m["role"]=="user": self._append("You", m["content"], "#38bdf8")
                        elif m["role"]=="assistant": self._append("Pal", m["content"], "#a78bfa")
                    self.chat_history.extend(saved)
            except Exception as e: print("load:", e)

if __name__ == "__main__":
    app = PalApp(); app.mainloop()
