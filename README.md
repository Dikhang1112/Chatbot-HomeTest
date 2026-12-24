# Chatbot-HomeTest
The experimental AI chatbot project establishes a supervised, automated data-scraping process designed for learning and knowledge reinforcement.

## Setup

You need Python 3.13 and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```shell
git clone https://github.com/Dikhang1112/Chatbot-HomeTest.git
cd Chatbot-HomeTest
```

Create a virtual environment and install the packages.

Windows (PowerShell):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS or Linux:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Run locally

The program reads the key from the `API_KEY` environment variable. It does not load `.env` by itself.

Windows (PowerShell):

```powershell
$env:API_KEY = "your-gemini-api-key"
.venv\Scripts\python.exe main.py
```

macOS or Linux:

```bash
API_KEY="your-gemini-api-key" .venv/bin/python main.py
```

It downloads every published article from support.optisigns.com, writes each one to `articles-md/<article_id>.md`, and syncs the files with a Gemini File Search store named `optibot-articles`: it uploads new and changed articles, skips unchanged ones, and deletes articles that are gone from the site. It exits with 0 on success and 1 on failure. After a failed run, run it again: it continues from what is already in the store.

Run the offline tests, which need no key (on macOS or Linux, use `.venv/bin/python`):

```powershell
.venv\Scripts\python.exe -m pytest -q
```
