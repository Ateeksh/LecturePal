from flask import (Flask, render_template, render_template_string, request,
                   redirect, url_for, flash, jsonify)
import csv, os, re, datetime, requests, json, uuid, threading

app = Flask(__name__)
CHAT_CSV = "dataset/ChatHistory.csv"
CHAT_FIELDS = ["email", "chat_id", "title", "messages", "updated_at"]
chat_lock = threading.Lock()
LOGIN_CSV = "dataset/LoginData.csv"
FILE_CSV = "dataset/FileData.csv"
FILE_DIR = "files"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.1:8b"        
FILE_FIELDS = ["email", "filename", "filepath", "category", "text_path", "uploaded_at"]


# ---------- setup ----------
def create_csv():
    os.makedirs("dataset", exist_ok=True)
    os.makedirs(FILE_DIR, exist_ok=True)
    if not os.path.exists(LOGIN_CSV):
        with open(LOGIN_CSV, "w", newline="") as f:
            csv.writer(f).writerow(["email", "password"])
    if not os.path.exists(FILE_CSV):
        with open(FILE_CSV, "w", newline="") as f:
            csv.writer(f).writerow(FILE_FIELDS)
    if not os.path.exists(CHAT_CSV):
        with open(CHAT_CSV, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(CHAT_FIELDS)


def safe(text):
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def user_files(email):
    create_csv()
    with open(FILE_CSV, "r", newline="") as f:
        return [r for r in csv.DictReader(f) if r["email"] == email]


# ---------- text extraction ----------
def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
        if ext in (".txt", ".md", ".csv"):
            with open(path, "r", errors="ignore") as f:
                return f.read()
        if ext == ".docx":
            import docx
            return "\n".join(p.text for p in docx.Document(path).paragraphs)
        if ext in (".mp3", ".wav", ".m4a", ".mp4", ".mkv", ".webm"):
            # lecture recordings -> transcript (needs: pip install faster-whisper)
            from faster_whisper import WhisperModel
            model = WhisperModel("base", compute_type="int8")
            segments, _ = model.transcribe(path)
            return " ".join(s.text for s in segments)
    except Exception as e:
        print("Could not extract text from", path, ":", e)
    return ""


# ---------- auth ----------
@app.route("/signup", methods=["GET", "POST"])




@app.route("/login", methods=["GET", "POST"])
def login():
    create_csv()
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        with open(LOGIN_CSV, "r", newline="") as f:
            for row in csv.DictReader(f):
                if row["email"] == email and row["password"] == password:
                    # sets localStorage then goes to /home
                    return render_template_string("""
                        <script>
                          localStorage.setItem("login", "true");
                          localStorage.setItem("email", {{ email|tojson }});
                          location.href = "/home";
                        </script>""", email=email)
        flash("Invalid email or password!")
        return redirect(url_for("login"))
    return render_template("login.html")


# ---------- pages ----------
@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html")


@app.route("/chat")
def chat_page():
    return render_template("chat.html")


# ---------- files ----------
@app.route("/upload", methods=["POST"])
def upload():
    create_csv()
    email = request.form.get("email", "")
    category = request.form.get("category", "notes")
    file = request.files.get("file")
    if not email or not file or file.filename == "":
        return jsonify(error="Missing email or file"), 400

    user_dir = os.path.join(FILE_DIR, safe(email))
    os.makedirs(user_dir, exist_ok=True)
    filename = safe(file.filename)
    filepath = os.path.join(user_dir, filename)
    file.save(filepath)

    # extract text once and cache it next to the file
    text = extract_text(filepath)
    text_path = filepath + ".txt"
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(text)

    with open(FILE_CSV, "a", newline="") as f:
        csv.writer(f).writerow([email, filename, filepath, category, text_path,
                                datetime.datetime.now().isoformat(timespec="seconds")])

    return jsonify(ok=True, filename=filename, category=category, has_text=bool(text.strip()))


@app.route("/files")
def files():
    email = request.args.get("email", "")
    return jsonify([{"filename": r["filename"], "category": r["category"],
                     "uploaded_at": r["uploaded_at"]} for r in user_files(email)])


# ---------- chat ----------
def retrieve(email, query, max_chars=6000):
    """Very simple retrieval: split files into chunks, rank by shared words with the question."""
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
    chunks = []
    for r in user_files(email):
        try:
            with open(r["text_path"], "r", encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        for i in range(0, len(text), 1200):
            chunk = text[i:i + 1200]
            score = sum(1 for w in words if w in chunk.lower())
            chunks.append((score, f"[{r['filename']} | {r['category']}]\n{chunk}"))
    chunks.sort(key=lambda c: c[0], reverse=True)
    out, total = [], 0
    for score, chunk in chunks:
        if total + len(chunk) > max_chars:
            break
        out.append(chunk)
        total += len(chunk)
    return "\n\n".join(out)

@app.route("/delete_file", methods=["POST"])
def delete_file():
    create_csv()

    data = request.get_json() or {}
    email = data.get("email", "")
    filename = data.get("filename", "")

    if not email or not filename:
        return jsonify(error="Missing email or filename"), 400

    # Read all file records
    with open(FILE_CSV, "r", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # Find the file belonging to this user
    matching = [
        r for r in rows
        if r["email"] == email and r["filename"] == filename
    ]

    if not matching:
        return jsonify(error="File not found"), 404

    # Delete the physical files
    for r in matching:
        for path in (r["filepath"], r["text_path"]):
            if path and os.path.isfile(path):
                os.remove(path)

    # Remove the records from CSV
    rows = [
        r for r in rows
        if not (r["email"] == email and r["filename"] == filename)
    ]

    with open(FILE_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FILE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    return jsonify(ok=True, message="File deleted successfully")

@app.route("/chat_api", methods=["POST"])
def chat_api():
    data = request.get_json()
    email = data.get("email", "")
    message = data.get("message", "")
    chat_id = data.get("chat_id") or uuid.uuid4().hex

    stored = get_chat(email, chat_id)
    saved = json.loads(stored["messages"]) if stored else []
    history = saved[-10:]          # only the last 10 go to the model; all are stored

    context = retrieve(email, message)
    system = (
        "You are a friendly study tutor. The student's uploaded material "
        "(notes, lecture transcripts, past papers, answers) is below. "
        "Use it to teach topics, answer lecture-specific questions, and write practice "
        "questions or mock papers in the style of any past papers. "
        "If the material doesn't cover something, say so, then help from general knowledge.\n\n"
        "STUDENT MATERIAL:\n" + (context or "(no files uploaded yet)")
    )
    messages = [{"role": "system", "content": system}] + history + \
               [{"role": "user", "content": message}]
    try:
        r = requests.post(OLLAMA_URL, json={"model": MODEL, "messages": messages,
                                            "stream": False}, timeout=300)
        r.raise_for_status()
        reply = r.json()["message"]["content"]
    except Exception as e:
        return jsonify(reply=f"Couldn't reach Ollama ({e}). Is `ollama serve` running "
                             f"and is the model '{MODEL}' pulled?"), 500

    saved += [{"role": "user", "content": message},
              {"role": "assistant", "content": reply}]
    save_chat(email, chat_id, saved)
    return jsonify(reply=reply, chat_id=chat_id)


@app.route("/chats")
def chats():
    email = request.args.get("email", "")
    rows = [r for r in read_chats() if r["email"] == email]
    rows.sort(key=lambda r: r["updated_at"], reverse=True)
    return jsonify([{"chat_id": r["chat_id"], "title": r["title"],
                     "updated_at": r["updated_at"]} for r in rows])


@app.route("/chat_get")
def chat_get():
    chat = get_chat(request.args.get("email", ""), request.args.get("chat_id", ""))
    if not chat:
        return jsonify(error="Chat not found"), 404
    return jsonify(title=chat["title"], messages=json.loads(chat["messages"]))


@app.route("/delete_chat", methods=["POST"])
def delete_chat():
    data = request.get_json() or {}
    email, chat_id = data.get("email", ""), data.get("chat_id", "")
    with chat_lock:
        rows = read_chats()
        kept = [r for r in rows if not (r["email"] == email and r["chat_id"] == chat_id)]
        if len(kept) == len(rows):
            return jsonify(error="Chat not found"), 404
        write_chats(kept)
    return jsonify(ok=True)

# ---------- chat history ----------
def read_chats():
    create_csv()
    with open(CHAT_CSV, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_chats(rows):
    with open(CHAT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CHAT_FIELDS)
        w.writeheader()
        w.writerows(rows)


def get_chat(email, chat_id):
    for r in read_chats():
        if r["email"] == email and r["chat_id"] == chat_id:
            return r
    return None


def save_chat(email, chat_id, messages):
    with chat_lock:
        rows = read_chats()
        now = datetime.datetime.now().isoformat(timespec="seconds")
        for r in rows:
            if r["email"] == email and r["chat_id"] == chat_id:
                r["messages"] = json.dumps(messages)
                r["updated_at"] = now
                break
        else:
            first = next((m["content"] for m in messages if m["role"] == "user"), "New chat")
            rows.append({"email": email, "chat_id": chat_id, "title": first[:50],
                         "messages": json.dumps(messages), "updated_at": now})
        write_chats(rows)


if __name__ == "__main__":
    create_csv()
    app.run(debug=True, host="127.0.0.1", port=5000)