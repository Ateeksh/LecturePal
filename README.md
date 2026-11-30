# LecturePal 🎓
**An AI-powered lecture assistant that transforms your learning materials into personalised revision notes, summaries, quizzes, and study plans.**

## The Problem
`Students often have their learning materials scattered across multiple platforms and documents, including lecture recordings, notes, past papers, answers, and syllabus documents.
Organising these resources and turning them into effective revision materials can be time-consuming and overwhelming.
**LecturePal aims to solve this problem** by providing a centralised AI-powered study platform where students can upload their learning materials and use artificial intelligence to make studying easier, more organised, and more effective.`

## How It Works

LecturePal is a web application built using Python and Flask, with an HTML, CSS, and JavaScript frontend.
Users upload their learning materials through the web interface. The Flask backend handles file uploads, document processing, and communication with the AI model running locally through Ollama.
The AI uses the uploaded materials as context to generate useful study resources, helping students understand and revise their course content.

### System Architecture
The following diagram illustrates the planned system architecture:
![Architecture Diagram](Untitled%20Diagram.drawio.png)

### MVP Features

The Minimum Viable Product (MVP) aims to include the following features:

- **File Upload:** Upload and organise lecture recordings, notes, past papers, answers, and syllabus documents.
- **AI Chat:** Ask questions about uploaded learning materials and receive AI-generated answers.
- **AI File Selection:** Select specific uploaded documents to provide context for AI responses.
- **AI Study Plan Generator:** Generate personalised study plans based on course materials and learning goals.

## Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend | Python | Application logic and processing |
| Web Framework | Flask | Handles HTTP requests and application routes |
| AI Framework | Ollama | Runs the AI model locally |
| AI Model | Llama 3.2 | Generates AI-powered study resources |
| Frontend | HTML | Structures web pages |
| Styling | CSS | Designs the user interface |
| Frontend Logic | JavaScript | Handles user interactions and backend communication |
| Database | CSV | Stores application data |
| HTTP Requests | Requests | Communicates with local AI services |

### Why These Technologies?

- **Python:** Provides a straightforward way to handle backend logic, document processing, and AI integration.
- **Flask:** A lightweight framework that makes it easy to build the web application.
- **Ollama:** Allows AI models to run locally without relying on a hosted AI API.
- **Llama 3.2:** Provides the language model used to generate study resources.
- **CSV:** Provides a simple storage solution for the initial MVP.

## Setup Instructions

Follow these instructions to clone and run LecturePal locally.

### 1. Prerequisites

Before getting started, install:

- Python 3.10 or newer
- Git
- Ollama

Download Ollama from: https://ollama.com/

### 2. Clone the Repository
https://github.com/Ateeksh/LecturePal

Replace `YOUR_GITHUB_REPOSITORY_URL` with the URL of your GitHub repository.

### 3. Create a Python Virtual Environment
Some computers may need to replace "python" with python3
Create a virtual environment:

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**macOS / Linux:**
```bash
source venv/bin/activate
```

### 4. Install Dependencies

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the required Python libraries:

```bash
pip install flask requests ollama
```

If a `requirements.txt` file is included in the repository, you can instead install dependencies using:

```bash
pip install -r requirements.txt
```

### 5. Install the AI Model

Make sure Ollama is installed and running.

Download the Llama 3.2 model:

```bash
ollama pull llama3.2
```

Ollama will download the model locally so LecturePal can communicate with it.

### 6. Run the Application

Start the Flask application using the appropriate entry-point file.

For example, if your backend file is called `server.py`:

```bash
python server.py
```

If your Flask application uses a different filename, replace `server.py` with the correct filename.

Open the local URL displayed in your terminal (typically):

```text
http://127.0.0.1:5000
```

You should now be able to access LecturePal through your browser.

## Example Usage

The following illustrates the intended MVP workflow.

**Example input:**

A student uploads lecture notes covering photosynthesis and asks LecturePal:

```text
Create a 5-question quiz based on my uploaded
lecture notes about photosynthesis.
```

**Example output:**

```text
LecturePal - Photosynthesis Quiz

1. What is the primary purpose of photosynthesis?

A) To release energy from glucose
B) To convert light energy into chemical energy
C) To absorb oxygen
D) To produce carbon dioxide

Correct Answer: B

2. Which organelle is responsible for photosynthesis?

A) Mitochondria
B) Nucleus
C) Chloroplast
D) Ribosome

Correct Answer: C

...

Quiz generated using your uploaded lecture materials.
```

## Roadmap

### MVP Development

- [x] Set up Flask backend and project structure.
- [x] Build the frontend using HTML, CSS, and JavaScript.
- [x] Created CSV databsed
- [x] Login/signup
- [x] Implement file upload functionality.
- [x] Integrate Ollama with Llama 3.2.
- [x] Implement AI chat functionality.
- [x] Implement AI file selection and document context.
- [x] Implement AI quiz generation.
- [x] Implement AI study plan generation.
- [x] Test the application and improve usability.
- [x] Add scheduling feature ( Database to store old chats )
- [x] Add comments 
- [x] **Structure:** Making the project look nicer with CSS
- [x] **Make Files:** Add the ability for the AI to make files 
- [x] **Embedding:**  Use an embedding model on the file to make the identification of chunks better


### Future Development

- [ ] **Personal Live Tutoring:** Introduce interactive AI tutoring sessions where students can ask questions and receive explanations in real time.
- [ ] **Student Community:** Create a social platform where students can connect with others studying similar subjects or working at a similar academic level.
- [ ] **Duolingo for Courses:** Introduce gamified learning, daily challenges, progress tracking, and rewards to encourage consistent studying.

## Demo

**Video Walkthrough:** 
https://drive.google.com/drive/folders/1g-_7WAlYC3EMpWaZuLm-xpzt5OC8gHLw?usp=sharing


The walkthrough will demonstrate the main LecturePal features, including uploading learning materials, interacting with the AI assistant, and generating revision resources.

---

*LecturePal – Making studying smarter, simpler, and more effective.*



### Scheduled feature 
The scheduled feature was adding a csv file to store all previous conversations that the user can access and see. 

