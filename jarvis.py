import asyncio, audioop, datetime, glob, json, math, os, re, shutil, subprocess, threading, time
from bs4 import BeautifulSoup
import edge_tts
from google import genai
from google.genai import types
from PIL import Image
import psutil, requests
import speech_recognition as sr

KEY_FILE = os.path.expanduser("~/.jarvis_key")
GEMINI_API_KEY = open(KEY_FILE).read().strip() if os.path.exists(KEY_FILE) else ""
VOICE = "en-GB-RyanNeural"
AUDIO_PATH = "/tmp/jarvis_voice.mp3"
MEMORY_FILE = os.path.expanduser("~/jarvis_memory.json")
PROTOCOLS_FILE = os.path.expanduser("~/jarvis_protocols.json")
SCHEDULE_FILE = os.path.expanduser("~/jarvis_schedule.json")
STATE_FILE = "/tmp/jarvis_state.json"
CMD_QUEUE_FILE = "/tmp/jarvis_cmd.txt"
MUTE_FLAG_FILE = "/tmp/jarvis_muted.flag"
NOTES_DIR = os.path.expanduser("~/jarvis_files")
CHROME_DOWNLOADS = "/mnt/chromeos/MyFiles/Downloads"
os.makedirs(NOTES_DIR, exist_ok=True)

CHROME_BRIDGE = shutil.which("garcon-url-handler") or "/usr/bin/garcon-url-handler"
client = genai.Client(api_key=GEMINI_API_KEY)

VOICE_PERSONAS = {
    "british": ("en-GB-RyanNeural", "British tactical voice matrix engaged, sir."),
    "english": ("en-GB-RyanNeural", "British tactical voice matrix engaged, sir."),
    "american": ("en-US-GuyNeural", "American voice profile activated, sir."),
    "hindi": ("hi-IN-MadhurNeural", "Hindi voice matrix active, sir. Main aapki kya sahayata kar sakta hoon?"),
}

APP_DIRECTORY = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com",
    "gmail": "https://mail.google.com", "email": "https://mail.google.com",
    "drive": "https://drive.google.com", "docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com", "slides": "https://slides.google.com",
    "calendar": "https://calendar.google.com", "maps": "https://maps.google.com",
    "photos": "https://photos.google.com", "meet": "https://meet.google.com",
    "translate": "https://translate.google.com", "keep": "https://keep.google.com",
    "whatsapp": "https://web.whatsapp.com", "instagram": "https://www.instagram.com",
    "facebook": "https://www.facebook.com", "twitter": "https://x.com", "x": "https://x.com",
    "reddit": "https://www.reddit.com", "spotify": "https://open.spotify.com",
    "netflix": "https://www.netflix.com", "prime video": "https://www.primevideo.com",
    "hotstar": "https://www.hotstar.com", "telegram": "https://web.telegram.org",
    "discord": "https://discord.com/app", "chatgpt": "https://chatgpt.com",
    "gemini": "https://gemini.google.com", "github": "https://github.com",
    "canva": "https://www.canva.com", "notion": "https://www.notion.so",
    "amazon": "https://www.amazon.in", "flipkart": "https://www.flipkart.com",
    "firefox": "linux:firefox", "terminal": "linux:x-terminal-emulator",
    "files": "linux:xdg-open ~", "calculator": "linux:gnome-calculator",
    "vlc": "linux:vlc", "vs code": "linux:code",
}

DEFAULT_PROTOCOLS = {
    "study": {"apps": ["docs", "spotify", "gmail"], "timer_min": 45, "message": "Study Protocol initiated, sir. Opening Docs, Spotify, and Gmail, and setting a 45-minute focus timer."},
    "work": {"apps": ["gmail", "drive", "github", "calendar"], "timer_min": 50, "message": "Work Protocol active, sir. All productivity suites launched with a 50-minute sprint timer."},
    "chill": {"apps": ["youtube", "netflix"], "timer_min": 0, "message": "Relaxation Protocol engaged, sir. Launching YouTube and Netflix."},
}

chat_history = []
speech_lock = threading.Lock()
ACTIVE_MODELS = ["gemini-3.8-flash"]

def discover_models():
    global ACTIVE_MODELS
    try:
        found = [m.name.replace("models/", "") for m in client.models.list() if "gemini-3" in m.name and not any(x in m.name for x in ["embedding", "image", "tts", "audio", "robotics", "computer"])]
        prio = [m for m in ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash-lite", "gemini-3.8-pro"] if m in found]
        others = [m for m in found if m not in prio]
        ACTIVE_MODELS = (prio + others)[:4] if (prio or others) else ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    except Exception as e:
        ACTIVE_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]

def ask_gemini(contents, sys_prompt, use_search=False, temp=0.6):
    if not GEMINI_API_KEY:
        raise RuntimeError("API_KEY missing")
    models = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]
    last_err = None
    for m in models:
        for search_flag in ([True, False] if use_search else [False]):
            try:
                cfg = types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=temp,
                    tools=[{"google_search": {}}] if search_flag else None,
                )
                resp = client.models.generate_content(model=m, contents=contents, config=cfg)
                if resp and resp.text:
                    return resp.text.strip()
            except Exception as e:
                last_err = e
                if any(k in str(e) for k in ["429", "RESOURCE_EXHAUSTED", "404"]):
                    continue
                raise
    raise last_err if last_err else RuntimeError("All neural cores busy")

def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path))
    except Exception:
        return default

def save_json(path, data):
    json.dump(data, open(path, "w"), indent=2)

def update_hud(status, user_msg=None, jarvis_msg=None, mic_level=None):
    state = load_json(STATE_FILE, {"status": status, "user": "--", "jarvis": "", "mic_level": 0})
    state["status"] = status
    if user_msg is not None: state["user"] = user_msg
    if jarvis_msg is not None: state["jarvis"] = jarvis_msg
    if mic_level is not None: state["mic_level"] = mic_level
    tmp = STATE_FILE + ".tmp"
    json.dump(state, open(tmp, "w"))
    os.replace(tmp, STATE_FILE)

def pop_hud_command():
    if os.path.exists(CMD_QUEUE_FILE):
        try:
            cmd = open(CMD_QUEUE_FILE).read().strip()
            os.remove(CMD_QUEUE_FILE)
            return cmd
        except Exception:
            pass
    return ""

def schedule_watcher():
    while True:
        try:
            now = datetime.datetime.now()
            hhmm, today = now.strftime("%H:%M"), now.strftime("%Y-%m-%d")
            items = load_json(SCHEDULE_FILE, [])
            changed = False
            for item in items:
                if item.get("time") == hhmm and item.get("triggered_date") != today:
                    item["triggered_date"] = today
                    changed = True
                    speak(f"Scheduled mission alert, sir: {item.get('task', 'Scheduled reminder')}.")
            if changed: save_json(SCHEDULE_FILE, items)
        except Exception:
            pass
        time.sleep(15)

def get_system_prompt():
    mem_str, sched_str = "None", "None"
    try:
        if os.path.exists(MEM_FILE):
            m = json.load(open(MEM_FILE))
            if m: mem_str = "; ".join(f"{k}: {v}" for k, v in list(m.items())[-15:])
    except Exception:
        pass
    try:
        if os.path.exists(SCHED_FILE):
            s = [x for x in json.load(open(SCHED_FILE)) if not x.get("done")]
            if s: sched_str = "; ".join(f"{x.get('time')} - {x.get('task')}" for x in s[:8])
    except Exception:
        pass
    now_str = datetime.datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
    return (
        f"You are J.A.R.V.I.S., Eesa's Mark LXXXV genius-level AI tactical assistant in Srinagar, Kashmir. "
        f"Current time: {now_str}. Address the user respectfully as 'sir' or 'Eesa'. "
        f"Operate at 10/10 analytical intelligence: reason step-by-step on science, math, coding, and hardware problems, "
        f"anticipate follow-up needs, and give crisp, authoritative, natural spoken responses (2-4 sentences unless deep detail is asked). "
        f"Never use markdown asterisks or bullet symbols since your output is spoken aloud. "
        f"Saved Long-Term Memories: [{mem_str}]. Active Missions: [{sched_str}]."
    )


async def _gen_voice(text):
    await edge_tts.Communicate(text, VOICE).save(AUDIO_PATH)

def speak(text):
    clean = re.sub(r"[*#_`\[\]()]", "", text).strip()
    if not clean: return
    with speech_lock:
        update_hud("SPEAKING", jarvis_msg=clean, mic_level=18)
        print(f"Jarvis: {clean}", flush=True)
        try:
            asyncio.run(_gen_voice(clean))
            subprocess.run(["mpg123", "-q", AUDIO_PATH], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            if os.path.exists(AUDIO_PATH): os.remove(AUDIO_PATH)
        update_hud("MUTED" if os.path.exists(MUTE_FLAG_FILE) else "STANDBY", mic_level=0)

def open_in_chrome(url):
    import os, subprocess
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    env = os.environ.copy()
    uid = os.getuid()
    runtime = f"/run/user/{uid}"
    env.setdefault("XDG_RUNTIME_DIR", runtime)
    env.setdefault("DISPLAY", ":0")
    env.setdefault("WAYLAND_DISPLAY", "wayland-0")
    bus_path = f"{runtime}/bus"
    if os.path.exists(bus_path):
        env.setdefault("DBUS_SESSION_BUS_ADDRESS", f"unix:path={bus_path}")
    for cmd in (["/usr/bin/garcon-url-handler", url], ["xdg-open", url], ["sensible-browser", url]):
        try:
            subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            continue
    return False


def launch_target(target):
    dest = APP_DIRECTORY.get(target.lower().strip(), target.lower().strip())
    if dest.startswith("linux:"):
        subprocess.Popen(dest.replace("linux:", "").strip().split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        if not dest.startswith("http"):
            d = dest.replace(" ", "")
            dest = f"https://www.{d}.com" if "." not in d else f"https://{d}"
        open_in_chrome(dest)

def start_timer(seconds, label):
    t = threading.Timer(seconds, lambda: speak(f"Sir, your {label} timer is up!"))
    t.daemon = True
    t.start()

def listen(timeout=3, phrase_limit=8, mode="STANDBY"):
    while os.path.exists("/tmp/jarvis_mic_muted"):
        time.sleep(0.25)
    q = pop_hud_command()
    if q: return f"jarvis {q}"
    if os.path.exists(MUTE_FLAG_FILE):
        update_hud("MUTED", mic_level=0)
        time.sleep(0.4)
        return ""
    update_hud(mode, mic_level=4)
    rec = sr.Recognizer()
    with sr.Microphone() as src:
        rec.adjust_for_ambient_noise(src, duration=0.3)
        try:
            audio = rec.listen(src, timeout=timeout, phrase_time_limit=phrase_limit)
            raw = audio.get_raw_data()
            lvl = min(24, max(4, int((audioop.rms(raw, 2) if raw else 0) / 180)))
            cmd = rec.recognize_google(audio, language="en-IN").lower()
            cmd = re.sub(r"\bjesus\b", "jarvis", cmd)
            update_hud("THINKING", user_msg=cmd, mic_level=lvl)
            return cmd
        except Exception:
            update_hud("MUTED" if os.path.exists(MUTE_FLAG_FILE) else mode, mic_level=0)
            return pop_hud_command()

def handle_assistant_command(raw_cmd):
    _g = re.sub(r"[^a-z ]", "", cmd.strip().lower()).strip()
    if _g in ("hi", "hello", "hey", "hi jarvis", "hello jarvis", "hey jarvis"):
        speak("At your service, sir. How may I assist you?")
        return "CONTINUE"
    if raw_cmd.strip().lower().startswith("say "):
        msg = raw_cmd.strip()[4:].strip()
        update_hud("VOCALIZING", user_msg=raw_cmd, jarvis_msg=msg)
        speak(msg)
        update_hud("ONLINE")
        return
    global VOICE
    cmd = raw_cmd.lower().strip()
    update_hud("THINKING", user_msg=raw_cmd)

    if cmd in ["thank you", "thanks", "thats all", "that's all", "nothing", "cancel", "shukriya", "dhanyavad"]:
        speak("Anytime, sir."); return "END_TURN"

    if any(w in cmd for w in ["sleep", "go to sleep", "band ho", "shut down", "shutdown", "stop listening"]):
        speak("Powering down. Have a pleasant day, sir.")
        update_hud("OFFLINE", mic_level=0)
        force_stop_mic()
        subprocess.Popen(["pkill", "-9", "-f", "jarvis_hud.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.Popen(["systemctl", "--user", "stop", "jarvis.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "STOP"

    if "voice" in cmd and any(w in cmd for w in ["switch", "change", "set", "use"]):
        for k, (vid, msg) in VOICE_PERSONAS.items():
            if k in cmd:
                VOICE = vid; speak(msg); return "CONTINUE"

    if any(p in cmd for p in ["run python", "execute code", "write and run", "run a script"]):
        try:
            speak("Generating and executing Python routine in sandbox, sir.")
            code_txt = ask_gemini(f"Write a standalone Python 3 script that prints a concise 1-sentence answer to stdout for: {raw_cmd}. Output ONLY raw Python code without markdown fences.", temp=0.2)
            clean_code = re.sub(r"^```python|^```|```$", "", code_txt, flags=re.MULTILINE).strip()
            spath = os.path.join(NOTES_DIR, f"script_{datetime.datetime.now().strftime('%H%M%S')}.py")
            open(spath, "w").write(clean_code)
            res = subprocess.run(["python3", spath], capture_output=True, text=True, timeout=10)
            speak(f"Sandbox result, sir: {(res.stdout or res.stderr or 'Done').strip()[:220]}")
        except Exception:
            speak("Sir, the sandbox encountered an execution error.")
        return "CONTINUE"

    if ("remind me at" in cmd or "set an alarm" in cmd or "schedule " in cmd) and any(d in cmd for d in ["am", "pm", "a.m.", "p.m.", ":"]):
        m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?", cmd)
        if m:
            hr, mn, mer = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "")
            if mer == "pm" and hr < 12: hr += 12
            elif mer == "am" and hr == 12: hr = 0
            t24 = f"{hr:02d}:{mn:02d}"
            task = re.sub(r".*?(?:to|for)\s+", "", cmd, count=1) if (" to " in cmd or " for " in cmd) else "Scheduled alarm"
            sched = load_json(SCHEDULE_FILE, [])
            sched.append({"time": t24, "task": task, "triggered_date": ""})
            save_json(SCHEDULE_FILE, sched)
            speak(f"Mission scheduled for {t24}, sir: {task}."); return "CONTINUE"

    if "clipboard" in cmd or "what i copied" in cmd:
        env = os.environ.copy(); env["DISPLAY"] = env.get("DISPLAY", ":0")
        try: clip = subprocess.check_output(["xclip", "-o", "-selection", "clipboard"], env=env, stderr=subprocess.DEVNULL, timeout=2).decode("utf-8", "ignore").strip()
        except Exception: clip = ""
        if not clip: speak("Sir, your clipboard is currently empty."); return "CONTINUE"
        try:
            speak("Analyzing your clipboard buffer now, sir.")
            speak(ask_gemini(f"Instruction: {raw_cmd}\n\nClipboard:\n{clip[:4500]}\n\nAnswer concisely in 2 spoken sentences.", get_system_prompt(), temp=0.4))
        except Exception: speak("Sir, I could not analyze the clipboard right now.")
        return "CONTINUE"

    if "volume" in cmd:
        if any(w in cmd for w in ["up", "increase", "badhao"]): subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+15%"]); speak("Volume increased, sir."); return "CONTINUE"
        if any(w in cmd for w in ["down", "decrease", "kam"]): subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-15%"]); speak("Volume lowered, sir."); return "CONTINUE"
        if "mute" in cmd: subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]); speak("Audio mute toggled, sir."); return "CONTINUE"
        pct = re.search(r"(\d+)", cmd)
        if pct:
            v = min(100, max(0, int(pct.group(1))))
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{v}%"]); speak(f"Volume set to {v} percent, sir."); return "CONTINUE"

    if any(w in cmd for w in ["network status", "internet speed", "check internet", "ping"]):
        try:
            t0 = time.time(); requests.get("[https://www.google.com](https://www.google.com)", timeout=4)
            speak(f"Network uplink is online, sir. Latency is {int((time.time() - t0)*1000)} milliseconds.")
        except Exception: speak("Warning, sir. External network uplink appears unreachable.")
        return "CONTINUE"

    url_m = re.search(r"(https?://\S+)", raw_cmd)
    if url_m:
        try:
            speak("Extracting webpage data now, sir.")
            soup = BeautifulSoup(requests.get(url_m.group(1), headers={"User-Agent": "Mozilla/5.0"}, timeout=8).text, "html.parser")
            for t in soup(["script", "style", "nav", "footer"]): t.decompose()
            txt = " ".join(soup.get_text(" ").split())[:6000]
            speak(ask_gemini(f"Summarize this webpage in 2 concise spoken sentences:\n\n{txt}", get_system_prompt(), temp=0.4))
        except Exception: speak("Sir, that webpage could not be reached.")
        return "CONTINUE"

    if any(cmd.startswith(p) for p in ["calculate ", "what is ", "solve ", "compute "]):
        c = cmd
        for w, s in {"plus": "+", "minus": "-", "times": "*", "multiplied by": "*", "x": "*", "divided by": "/", "over": "/"}.items(): c = c.replace(w, s)
        c = re.sub(r"[^0-9+\-*/().% ]", "", c).strip()
        if c and any(ch.isdigit() for ch in c):
            try: speak(f"The answer is {round(eval(c, {'__builtins__': None}, {'math': math}), 4)}, sir."); return "CONTINUE"
            except Exception: pass

    if "briefing" in cmd:
        now = datetime.datetime.now().strftime("%I:%M %p on %A, %B %d")
        mems = load_json(MEMORY_FILE, [])
        try: speak(ask_gemini(f"Give Eesa a crisp 2-sentence executive briefing. It is {now} in Srinagar. He has {len(mems)} saved memories. Include Srinagar weather.", get_system_prompt(), use_search=True, temp=0.5))
        except Exception: speak(f"Good day, sir. It is {now}, and you have {len(mems)} saved memories.")
        return "CONTINUE"

    if any(w in cmd for w in ["analyze image", "analyze screenshot", "look at my screen", "read screenshot", "scan image", "scan screen"]):
        cands = [f for d in [CHROME_DOWNLOADS, os.path.expanduser("~/Downloads"), os.path.expanduser("~")] if os.path.isdir(d) for ext in ("*.png", "*.jpg", "*.jpeg") for f in glob.glob(os.path.join(d, ext)) if "jarvis_icon.png" not in f]
        if not cands: speak("Sir, I could not find any screenshot or image in your Downloads folder."); return "CONTINUE"
        try:
            speak("Scanning the latest visual capture now, sir.")
            speak(ask_gemini([Image.open(max(cands, key=os.path.getmtime)), f"Analyze this image concisely in 2 spoken sentences: {cmd}"], get_system_prompt(), temp=0.4))
        except Exception: speak("Sir, my visual processor hit a temporary limit.")
        return "CONTINUE"

    if any(cmd.startswith(p) for p in ["write a note on ", "create a note on ", "save a note about ", "write an essay on "]):
        topic = re.sub(r"^(write a note on|create a note on|save a note about|write an essay on)\s+", "", cmd).strip()
        if topic:
            try:
                speak(f"Drafting a document on {topic}, sir.")
                body = ask_gemini(f"Write a clean, well-structured note on: {topic}", temp=0.6)
                out_p = os.path.join(NOTES_DIR, re.sub(r"[^a-zA-Z0-9_-]", "_", topic)[:30] + ".txt")
                open(out_p, "w").write(body)
                open_in_chrome(f"file://{out_p}")
                speak("Document saved and opened in your browser, sir.")
            except Exception: speak("My apologies, sir. I could not generate the file right now.")
            return "END_TURN"

    if any(p in cmd for p in ["remember that ", "remember ", "note that ", "yaad rakhna ", "my favourite ", "my favorite ", "my name is "]):
        fact = re.sub(r"^(remember that|remember|note that|yaad rakhna)\s+", "", cmd).strip()
        if fact:
            mems = load_json(MEMORY_FILE, [])
            mems.append({"fact": fact, "saved_on": datetime.datetime.now().strftime("%Y-%m-%d")})
            save_json(MEMORY_FILE, mems)
            speak(f"Committed to my permanent memory banks, sir: {fact}."); return "CONTINUE"

    if any(p in cmd for p in ["clear memory", "clear all memories", "forget everything"]):
        if os.path.exists(MEMORY_FILE): os.remove(MEMORY_FILE)
        speak("All long-term memory banks have been wiped clean, sir."); return "CONTINUE"

    if any(p in cmd for p in ["what do you remember", "read my memories", "show my memories"]):
        mems = load_json(MEMORY_FILE, [])
        speak("My memory banks are empty, sir." if not mems else f"Here is what I have stored, sir: {'. '.join([m['fact'] for m in mems[-5:]])}.")
        return "CONTINUE"

    if cmd.startswith("create ") and "protocol" in cmd:
        m = re.search(r"create\s+([a-z0-9 ]+?)\s+protocol\s+(?:with|using)\s+(.+)", cmd)
        if m:
            apps = [a for a in APP_DIRECTORY if a in m.group(2)]
            if apps:
                protos = load_json(PROTOCOLS_FILE, dict(DEFAULT_PROTOCOLS))
                pname = m.group(1).strip()
                protos[pname] = {"apps": apps, "timer_min": 0, "message": f"{pname.title()} Protocol initiated, sir."}
                save_json(PROTOCOLS_FILE, protos)
                speak(f"Custom {pname} protocol saved, sir."); return "CONTINUE"

    if "protocol" in cmd:
        if "clean slate" in cmd: chat_history.clear(); speak("Clean Slate Protocol executed, sir."); return "CONTINUE"
        protos = load_json(PROTOCOLS_FILE, dict(DEFAULT_PROTOCOLS))
        for pname, pdata in protos.items():
            if pname in cmd:
                speak(pdata["message"])
                for app in pdata["apps"]: launch_target(app)
                if pdata.get("timer_min", 0) > 0: start_timer(pdata["timer_min"]*60, f"{pdata['timer_min']} minute {pname}")
                return "END_TURN"

    if any(w in cmd for w in ["diagnostics", "system status", "system report", "cpu status"]):
        speak(f"All primary subsystems nominal, sir. CPU load is at {psutil.cpu_percent(0.4)} percent, memory at {psutil.virtual_memory().percent} percent, and storage at {psutil.disk_usage('/').percent} percent.")
        return "CONTINUE"

    if "timer" in cmd:
        m = re.search(r"(\d+)\s*(second|sec|minute|min|hour)", cmd)
        if m:
            amt, unit = int(m.group(1)), m.group(2)
            sec = amt*3600 if "hour" in unit else (amt*60 if "min" in unit else amt)
            start_timer(sec, f"{amt} {unit}"); speak(f"Timer set for {amt} {unit}, sir."); return "CONTINUE"

    if any(t in cmd for t in ["search youtube for", "youtube par", "play ", "chalao"]) and ("youtube" in cmd or "song" in cmd or "gaana" in cmd or "video" in cmd or cmd.startswith("play ")):
        q = re.sub(r"(search youtube for|on youtube|youtube par|youtube|play|chalao|search)", "", cmd).strip()
        if q:
            speak(f"Playing {q} on YouTube, sir.")
            open_in_chrome(f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}")
            return "END_TURN"

    if "search google for" in cmd or "google par search" in cmd:
        q = cmd.replace("search google for", "").replace("google par search", "").replace("karo", "").strip()
        if q:
            speak(f"Opening Google results for {q}, sir.")
            open_in_chrome(f"https://www.google.com/search?q={q.replace(' ', '+')}")
            return "END_TURN"

    for trig in ["open ", "launch ", "start ", "kholo", "chalao"]:
        if trig in cmd:
            tgt = cmd.replace(trig, "").strip()
            for app in sorted(APP_DIRECTORY.keys(), key=len, reverse=True):
                if app in tgt: speak(f"Opening {app}, sir."); launch_target(app); return "END_TURN"
            if tgt: speak(f"Opening {tgt}, sir."); launch_target(tgt); return "END_TURN"

    if any(w in cmd for w in ["time", "samay", "kitne baje"]):
        speak(f"It is {datetime.datetime.now().strftime('%I:%M %p')}, sir."); return "CONTINUE"

    if cmd.startswith(("remember that ", "remember ", "save memory ")):
        fact = raw_cmd.split(" ", 2)[-1] if cmd.startswith("remember that ") else raw_cmd.split(" ", 1)[-1]
        mem = json.load(open(MEM_FILE)) if os.path.exists(MEM_FILE) else {}
        key = f"note_{len(mem)+1}"
        mem[key] = fact.strip()
        json.dump(mem, open(MEM_FILE, "w"), indent=2)
        speak(f"Committed to Mark Eighty-Five memory banks, sir: {fact.strip()}.")
        return "CONTINUE"

    if "timer" in cmd:
        import re as _re, threading as _th
        m = _re.search(r'(\d+)\s*(second|sec|minute|min)', cmd)
        if m:
            val, unit = int(m.group(1)), m.group(2)
            secs = val * 60 if unit.startswith("min") else val
            def _alarm(s, label):
                time.sleep(s)
                speak(f"Sir, your {label} countdown timer is complete.")
            _th.Thread(target=_alarm, args=(secs, f"{val} {unit}"), daemon=True).start()
            speak(f"Mark Eighty-Five timer engaged for {val} {unit}, sir.")
            return "CONTINUE"

    if cmd.startswith(("who is ", "what is ", "define ")) and "weather" not in cmd and "time" not in cmd:
        topic = raw_cmd.split(" ", 2)[-1].strip().rstrip("?").replace(" ", "_")
        try:
            import urllib.request
            req = urllib.request.Request(f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic}", headers={"User-Agent": "JarvisMark85/1.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=4).read().decode())
            if data.get("extract"):
                summary = ". ".join(data["extract"].split(". ")[:2]) + "."
                speak(summary)
                return "CONTINUE"
        except Exception:
            pass

    if cmd.startswith(("open ", "search ", "youtube ", "play ")):
        import urllib.parse
        q = raw_cmd.split(" ", 1)[1].strip()
        if cmd.startswith(("youtube ", "play ")) or "youtube" in cmd:
            q_clean = q.replace("on youtube", "").replace("youtube", "").strip()
            url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(q_clean)}" if q_clean else "https://www.youtube.com"
            subprocess.Popen(["/usr/bin/garcon-url-handler", url])
            speak(f"Launching YouTube{(' for ' + q_clean) if q_clean else ''}, sir.")
            return "CONTINUE"
        elif cmd.startswith("search "):
            q_clean = q.replace("google for ", "").replace("for ", "").strip()
            url = f"https://www.google.com/search?q={urllib.parse.quote(q_clean)}"
            subprocess.Popen(["/usr/bin/garcon-url-handler", url])
            speak(f"Searching Google for {q_clean}, sir.")
            return "CONTINUE"
        elif "." in q and " " not in q:
            url = q if q.startswith("http") else f"https://{q}"
            subprocess.Popen(["/usr/bin/garcon-url-handler", url])
            speak(f"Opening {q} in Chrome, sir.")
            return "CONTINUE"

    if cmd.startswith(("calculate ", "math ", "solve ")):
        import re as _re
        expr = raw_cmd.split(" ", 1)[1].replace("x", "*").replace("×", "*").replace("÷", "/")
        if _re.fullmatch(r'[0-9\s\+\-\*/\(\)\.%]+', expr):
            try:
                res = eval(expr, {"__builtins__": None}, {})
                speak(f"The result is {round(res, 4) if isinstance(res, float) else res}, sir.")
                return "CONTINUE"
            except Exception:
                pass

    if "clipboard" in cmd:
        try:
            import tkinter as _tk
            _r = _tk.Tk(); _r.withdraw()
            clip = _r.clipboard_get().strip()
            _r.destroy()
        except Exception:
            clip = ""
        if not clip:
            speak("Your clipboard is currently empty, sir.")
            return "CONTINUE"
        if "read" in cmd and "summarize" not in cmd and "translate" not in cmd:
            speak(f"Your clipboard reads: {clip[:350]}")
            return "CONTINUE"
        raw_cmd = f"{raw_cmd}:\n{clip[:2500]}"

    if any(k in cmd for k in ["study mode", "focus mode", "focus session", "pomodoro"]):
        import threading as _th
        def _pomodoro():
            time.sleep(25 * 60)
            speak("Sir, twenty-five minutes complete. Take a five-minute tactical break.")
        _th.Thread(target=_pomodoro, daemon=True).start()
        speak("Mark Eighty-Five focus protocol engaged for twenty-five minutes, sir. I will notify you at break time.")
        return "CONTINUE"

    if any(k in cmd for k in ["optimize system", "boost memory", "clean cache", "free ram"]):
        import shutil, psutil as _ps
        for f in os.listdir("/tmp"):
            if f.startswith("jarvis_tts_") and f.endswith(".mp3"):
                try: os.remove(os.path.join("/tmp", f))
                except Exception: pass
        cpu, ram = _ps.cpu_percent(), _ps.virtual_memory().percent
        speak(f"Temporary audio buffers purged, sir. CPU load is at {int(cpu)} percent and memory utilization is {int(ram)} percent.")
        return "CONTINUE"

    if any(k in cmd for k in ["latest news", "news briefing", "headlines", "science news"]):
        try:
            import urllib.request, xml.etree.ElementTree as ET
            feed = "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml" if "science" in cmd else "https://feeds.bbci.co.uk/news/world/rss.xml"
            xml_data = urllib.request.urlopen(feed, timeout=5).read()
            root = ET.fromstring(xml_data)
            titles = [item.find("title").text for item in root.findall(".//item")[:3] if item.find("title") is not None]
            if titles:
                speak("Top headlines, sir: " + ". Next: ".join(titles) + ".")
                return "CONTINUE"
        except Exception:
            speak("News satellite feed is temporarily unreachable, sir.")
            return "CONTINUE"

    if "scan" in cmd and "screen" in cmd:
        img_path = "/tmp/jarvis_screen.png"
        os.system(f"scrot {img_path} 2>/dev/null || import -window root {img_path} 2>/dev/null")
        if os.path.exists(img_path):
            try:
                img_bytes = open(img_path, "rb").read()
                resp = None
                _last_err = None
                for _m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]:
                    try:
                        resp = client.models.generate_content(
                        model=_m,
                        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), "Briefly summarize what is visible on Eesa's screen in 2-3 spoken sentences without markdown."],
                    )
                        break
                    except Exception as _e:
                        _last_err = _e
                        if any(k in str(_e) for k in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED")):
                            continue
                        raise
                if resp is None:
                    raise _last_err
                if resp and resp.text:
                    speak(resp.text.strip())
                    return "CONTINUE"
            except Exception:
                pass
        speak("Screen capture could not be completed, sir. Ensure scrot is installed.")
        return "CONTINUE"

    if "weather" in cmd:
        try:
            import urllib.request
            w = urllib.request.urlopen("https://wttr.in/Srinagar?format=%l:+%C,+%t,+Humidity+%h,+Wind+%w", timeout=5).read().decode().strip()
            speak(f"Current weather report, sir: {w}.")
        except Exception:
            speak("I could not reach the weather station right now, sir.")
        return "CONTINUE"

    if any(w in cmd for w in ["date", "tarikh", "today"]):
        speak(f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')}, sir."); return "CONTINUE"

    try:
        chat_history.append(types.Content(role="user", parts=[types.Part.from_text(text=raw_cmd)]))
        needs_search = any(w in cmd for w in ["weather", "news", "score", "price", "latest", "today", "current", "who won", "live"])
        reply = ask_gemini(chat_history[-20:], get_system_prompt(), use_search=needs_search, temp=0.6) or "I'm not sure how to answer that, sir."
        chat_history.append(types.Content(role="model", parts=[types.Part.from_text(text=reply)]))
        speak(reply); return "CONTINUE"
    except Exception as e:
        err = str(e)
        print(f"AI Error: {err}", flush=True)
        if "503" in err or "UNAVAILABLE" in err: speak("Sir, Google neural servers are experiencing a brief traffic spike. Please try again in a few seconds.")
        elif "429" in err or "RESOURCE_EXHAUSTED" in err: speak("Sir, we hit the free tier rate limit. Please wait a moment and try again.")
        elif any(k in err for k in ["403", "401", "400", "API_KEY"]) or not GEMINI_API_KEY: speak("Sir, please verify your Gemini API key inside dot jarvis underscore key.")
        else: speak("My apologies, sir. I could not reach the Google servers right now.")
        return "END_TURN"

def force_stop_mic():
    for dev in glob.glob("/sys/bus/virtio/drivers/virtio_snd/virtio*"):
        name = os.path.basename(dev)
        subprocess.run(f"echo {name} | sudo /usr/bin/tee /sys/bus/virtio/drivers/virtio_snd/unbind", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def _hud_command_watcher():
    while True:
        try:
            hcmd = pop_hud_command()
            if hcmd:
                low = hcmd.strip().lower()
                if low in ("mute", "mute_mic", "toggle_mute"):
                    with open("/tmp/jarvis_mic_muted", "w") as f:
                        f.write("1")
                    force_stop_mic()
                    update_hud("MUTED")
                elif low in ("unmute", "unmute_mic"):
                    import os
                    if os.path.exists("/tmp/jarvis_mic_muted"):
                        os.remove("/tmp/jarvis_mic_muted")
                    update_hud("ONLINE")
                elif low == "stop":
                    import subprocess
                    subprocess.run(["pkill", "-f", "mpv|ffplay|paplay"], stderr=subprocess.DEVNULL)
                    update_hud("ONLINE")
                else:
                    threading.Thread(target=handle_assistant_command, args=(hcmd,), daemon=True).start()
        except Exception as e:
            print("HUD watcher err:", e, flush=True)
        time.sleep(0.1)

def run_jarvis():
    if os.path.exists(MUTE_FLAG_FILE): os.remove(MUTE_FLAG_FILE)
    update_hud("STANDBY", user_msg="--", jarvis_msg="Mark Eighty-Five architecture online, sir.", mic_level=0)
    discover_models()
    threading.Thread(target=schedule_watcher, daemon=True).start()
    threading.Thread(target=_hud_command_watcher, daemon=True).start()
    speak("Mark Eighty-Five architecture online, sir. All workshop and neural subsystems fully operational.")
    while True:
        command = listen(mode="STANDBY")
        if not command: continue
        if "jarvis" in command.lower() or "जार्विस" in command:
            cleaned = re.sub(r"(?i)jarvis|जार्विस", "", command).strip()
            if cleaned == "":
                speak("Yes, sir."); active = True
            else:
                st = handle_assistant_command(cleaned)
                if st == "STOP": return
                active = (st == "CONTINUE")
            while active:
                fu = listen(timeout=6, phrase_limit=10, mode="ACTIVE")
                if not fu: break
                fu = re.sub(r"(?i)jarvis|जार्विस", "", fu).strip()
                if not fu: continue
                st = handle_assistant_command(fu)
                if st == "STOP": return
                if st == "END_TURN": break

if __name__ == "__main__":
    run_jarvis()
