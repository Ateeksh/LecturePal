from flask import (Flask, render_template, render_template_string, request,
                   redirect, url_for, flash, jsonify)
import csv, os, re, datetime, requests, json, uuid, threading

app = Flask(__name__)
CHAT_CSV = "dataset/ChatHistory.csv"
CHAT_FIELDS = ["email", "chat_id", "title", "messages", "updated_at"]
app.secret_key = "any-string-you-like"
chat_lock = threading.Lock()
LOGIN_CSV = "dataset/LoginData.csv"
FILE_CSV = "dataset/FileData.csv"
FILE_DIR = "files"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.1:8b"        
FILE_FIELDS = ["email", "filename", "filepath", "category", "text_path", "uploaded_at"]


# ---------- setup ----------
#creates CSV file to initialise the project, avoids errors for new projects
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

#makes sure there are no " " in the emails and swaps it with "_"
#It checks for numbers, letters, "-" and "_"
def safe(text):
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)

#checks and returns all data from files from a user in an array 
def user_files(email):
    #creates csv if it doesn't exist to avoid errors
    create_csv()
    # Opens the CSV file in read mode and returns rows matching the user's email
    with open(FILE_CSV, "r", newline="") as f:
        return [r for r in csv.DictReader(f) if r["email"] == email]


# ---------- text extraction ----------
def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        #checks file type
        if ext == ".pdf":
            #uses pypdf to transcribe pdf
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
        if ext in (".txt", ".md", ".csv"):
            #Directly gets text from file
            with open(path, "r", errors="ignore") as f:
                return f.read()
        if ext == ".docx":
            #USES docx to get data from .docx files
            import docx
            return "\n".join(p.text for p in docx.Document(path).paragraphs)
        if ext in (".mp3", ".wav", ".m4a", ".mp4", ".mkv", ".webm"):
            # lecture recordings -> transcript 
            from faster_whisper import WhisperModel
            model = WhisperModel("base", compute_type="int8")
            segments, _ = model.transcribe(path)
            return " ".join(s.text for s in segments)
    except Exception as e:
        #if any error arrises
        print("Could not extract text from", path, ":", e)
    return ""


# ---------- auth ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    #creates csv if it doesn't exist to avoid errors
    create_csv()
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        # check if the email already exists
        with open(LOGIN_CSV, "r", newline="") as f:
            for row in csv.DictReader(f):
                if row["email"].strip().lower() == email:
                    flash("An account with that email already exists!")
                    return redirect(url_for("signup"))

        # save the new user
        with open(LOGIN_CSV, "a", newline="") as f:
            csv.writer(f).writerow([email, password])

        flash("Account created! Please log in.")
        return redirect(url_for("login"))

    return render_template("signup.html")


# Flask route for the login page.
# Supports both GET (displaying the login page) and POST (processing login details).
# This route can be used by the client to submit login information.
@app.route("/login", methods=["GET", "POST"])
def login():

    # Creates the login CSV file if it does not already exist,
    # preventing errors when trying to read a missing file.
    create_csv()

    # Checks whether the user has submitted the login form.
    if request.method == "POST":

        # Retrieves the email entered by the user in the login form.
        email = request.form["email"]

        # Retrieves the password entered by the user in the login form.
        password = request.form["password"]

        # Opens the login CSV file in read mode.
        # newline="" helps handle CSV line endings correctly.
        with open(LOGIN_CSV, "r", newline="") as f:

            # Reads the CSV file as dictionaries, using the column names
            # (such as "email" and "password") as dictionary keys.
            for row in csv.DictReader(f):

                # Checks whether the entered email and password
                # match a record stored in the CSV file.
                if row["email"] == email and row["password"] == password:

                    # If the credentials are correct, returns a page containing JavaScript.
                    # Sets the login status to true in the browser's localStorage.
                    # Stores the user's email in localStorage.
                    # Redirects the user to the home page.
                    return render_template_string("""
                        <script>
                          localStorage.setItem("login", "true");
                          localStorage.setItem("email", {{ email|tojson }});
                          location.href = "/home";
                        </script>""", email=email)

        # If no matching email and password are found,
        # displays an error message to the user.
        flash("Invalid email or password!")

        # Redirects the user back to the login page.
        return redirect(url_for("login"))

    # If the request method is GET, displays the login HTML template.
    return render_template("login.html")


# ---------- pages ----------
#Flask function, used for fetch request with client or rendering websites
#home route
@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html")

#Flask function, used for fetch request with client or rendering websites
#chat website
@app.route("/chat")
def chat_page():
    return render_template("chat.html")


# ---------- files ----------
#Flask function, used for fetch request with client or rendering websites
#Upload post request
@app.route("/upload", methods=["POST"])
def upload():
    #creates csv if it doesn't exist to avoid errors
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

#Flask function, used for fetch request with client or rendering websites
#Uploaf files, post request 
@app.route("/files")
def files():
    email = request.args.get("email", "")
    return jsonify([{"filename": r["filename"], "category": r["category"],
                     "uploaded_at": r["uploaded_at"]} for r in user_files(email)])


# ---------- chat ----------
def retrieve(email, query, max_chars=6000):
    """Very simple retrieval: split files into chunks, rank by shared words with the question."""
    # Extract unique words from the query, convert to lowercase,
    # and ignore words with fewer than 3 characters.
    words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
    # Store text chunks along with their relevance scores.

    chunks = []
    # Loop through all files belonging to the user.
    for r in user_files(email):
        try:
            # Open the file containing the extracted text.
            with open(r["text_path"], "r", encoding="utf-8") as f:
                text = f.read()
        # Skip files that cannot be opened or accessed.
        except OSError:
            continue
        # Split the file text into chunks of 1200 characters.
        for i in range(0, len(text), 1200):
            chunk = text[i:i + 1200]
            # Calculate relevance by counting how many query words
            # appear in the current chunk.
            score = sum(1 for w in words if w in chunk.lower())
            # Save the score and chunk, including its filename and category.
            chunks.append((score, f"[{r['filename']} | {r['category']}]\n{chunk}"))
    # Sort chunks by relevance score, highest score first.
    chunks.sort(key=lambda c: c[0], reverse=True)
    # Initialize the output list and character counter.
    out, total = [], 0
    # Select the most relevant chunks without exceeding max_chars.
    for score, chunk in chunks:
        # Stop adding chunks if the character limit would be exceeded.
        if total + len(chunk) > max_chars:
            break
        # Add the chunk to the output.
        out.append(chunk)
        # Update the total number of characters selected.
        total += len(chunk)
    # Combine selected chunks into one string, separated by blank lines.
    return "\n\n".join(out)

#Flask function, used for fetch request with client or rendering websites
#Post request to delete specified files 
@app.route("/delete_file", methods=["POST"])
def delete_file():
    #creates csv if it doesn't exist to avoid errors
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

# Flask route that handles POST requests from the frontend.
# Used when the client sends a message to the chatbot.
@app.route("/chat_api", methods=["POST"])
def chat_api():

    # Get the JSON data sent from the frontend (client-side).
    data = request.get_json()

    # Extract the student's email and message from the request.
    # Default to an empty string if either value is missing.
    email = data.get("email", "")
    message = data.get("message", "")

    # Get the existing chat ID, or generate a new unique ID
    # if this is a new conversation.
    chat_id = data.get("chat_id") or uuid.uuid4().hex

    # Retrieve the existing chat history from storage using
    # the student's email and chat ID.
    stored = get_chat(email, chat_id)

    # If a previous conversation exists, convert its stored JSON
    # messages into a Python list. Otherwise, start with an empty list.
    saved = json.loads(stored["messages"]) if stored else []

    # Only send the last 10 messages to the LLM to provide context
    # while keeping the prompt size manageable.
    # All previous messages remain saved in storage.
    history = saved[-10:]

    # Retrieve relevant information from the student's uploaded files
    # based on the current message (e.g. lecture notes or past papers).
    context = retrieve(email, message)

    # Create the system prompt that tells the LLM how to behave.
    # It instructs the model to act as a friendly study tutor and
    # explains how to use the student's uploaded learning materials.
    system = (
        "You are a friendly study tutor. The student's uploaded material "
        "(notes, lecture transcripts, past papers, answers) is below. "
        "Use it to teach topics, answer lecture-specific questions, and write practice "
        "questions or mock papers in the style of any past papers. "
        "If the material doesn't cover something, say so, then help from general knowledge.\n\n"

        # Add the retrieved student material to the system prompt.
        "STUDENT MATERIAL:\n" + (context or "(no files uploaded yet)")
    )

    # Construct the message list that will be sent to the LLM.
    # It contains:
    # 1. The system prompt (instructions and uploaded material).
    # 2. The previous conversation history.
    # 3. The student's latest message.
    messages = [{"role": "system", "content": system}] + history + \
               [{"role": "user", "content": message}]

    try:
        # Send a POST request to the Ollama API.
        # The request includes the model name, conversation messages,
        # and stream=False to receive the complete response at once.
        # The timeout allows up to 300 seconds for the model to respond.
        r = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False
            },
            timeout=300
        )

        # Raise an error if Ollama returns an unsuccessful HTTP status code.
        r.raise_for_status()

        # Extract the assistant's reply from Ollama's JSON response.
        reply = r.json()["message"]["content"]

    except Exception as e:
        # Handle errors such as Ollama not running, connection problems,
        # timeouts, or an unavailable model.
        # Return an error message to the frontend with HTTP status 500.
        return jsonify(
            reply=f"Couldn't reach Ollama ({e}). Is `ollama serve` running "
                  f"and is the model '{MODEL}' pulled?"
        ), 500

    # Add the student's latest message and the assistant's reply
    # to the full conversation history.
    saved += [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply}
    ]

    # Save the updated conversation history to storage.
    save_chat(email, chat_id, saved)

    # Return the assistant's reply and chat ID as JSON.
    # The frontend uses the chat ID to continue the same conversation.
    return jsonify(reply=reply, chat_id=chat_id)
#Flask function, used for fetch request with client or rendering websites
#Gets chat files as json and sends it to the website
@app.route("/chats")
def chats():
    email = request.args.get("email", "")
    rows = [r for r in read_chats() if r["email"] == email]
    rows.sort(key=lambda r: r["updated_at"], reverse=True)
    return jsonify([{"chat_id": r["chat_id"], "title": r["title"],
                     "updated_at": r["updated_at"]} for r in rows])

#Flask function, used for fetch request with client or rendering websites
#Gets specific chat
@app.route("/chat_get")
def chat_get():
    chat = get_chat(request.args.get("email", ""), request.args.get("chat_id", ""))
    if not chat:
        return jsonify(error="Chat not found"), 404
    return jsonify(title=chat["title"], messages=json.loads(chat["messages"]))

#Flask function, used for fetch request with client or rendering websites
#Deletes chat from history 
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
#gets chats from csv
def read_chats():
    #creates csv if it doesn't exist to avoid errors
    create_csv()
    # Opens the CSV file in read mode
    with open(CHAT_CSV, "r", newline="", encoding="utf-8") as f:
        # Reads the CSV data and converts each row into a dictionary
        # Returns all chat records as a list
        return list(csv.DictReader(f))

#write chats into csv file
def get_chat(email, chat_id):
    # Loops through all saved chat records
    for r in read_chats():

        # Checks whether the email and chat ID match the requested chat
        if r["email"] == email and r["chat_id"] == chat_id:
            # Returns the matching chat record
            return r

    # Returns None if no matching chat is found
    return None

#get specific chats from a specific user and a chat id
def get_chat(email, chat_id):
    for r in read_chats():
        if r["email"] == email and r["chat_id"] == chat_id:
            return r
    return None

#saves chat and other details in csv file 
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

def write_chats(rows):
    with open(CHAT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CHAT_FIELDS)
        w.writeheader()
        w.writerows(rows)
        
#Only runs if main file, otherwise won't run
if __name__ == "__main__":
    #creates csv if it doesn't exist to avoid errors
    create_csv()
    app.run(debug=True, host="127.0.0.1", port=5000)