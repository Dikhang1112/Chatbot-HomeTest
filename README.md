# Chatbot-HomeTest
The experimental AI chatbot project establishes a supervised, automated data-scraping process designed for learning and knowledge reinforcement.

The program runs once. It downloads every published article from support.optisigns.com, converts each one to Markdown, and syncs the files with a Gemini File Search store named `optibot-articles`: it uploads new and changed articles, skips unchanged ones, and deletes articles that are gone from the site. It exits with 0 on success and 1 on failure.

The first run with a new key uploads about 400 articles one at a time and can take up to an hour. Later runs upload only the changes and usually take under a minute. After a failed run, run it again: it continues from what is already in the store.

Run the offline tests, which need no key, with `python -m pytest -q` from the virtual environment.

## Setup

You need Docker, or Python 3.13, and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```shell
git clone https://github.com/Dikhang1112/Chatbot-HomeTest.git
cd Chatbot-HomeTest
```

## How to run locally

With Docker:

```shell
docker build -t main.py .
docker run -e API_KEY=your-gemini-api-key main.py
```

With Python on Windows (PowerShell):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:API_KEY = "your-gemini-api-key"
.venv\Scripts\python.exe main.py
```

## Chunking strategy

- Each chunk holds up to 300 words, and 30 words overlap with the next chunk. On the 399 articles, 95% of sections fit in one chunk, so most steps stay together. Smaller chunks split more sections, and larger ones mix more topics.
- The `Article URL:` line is repeated under every heading, so about 95% of chunks carry the link that the assistant must cite.
- Gemini does not return the number of chunks, so the log shows an estimate based on the word count.

## Daily job logs

The job runs once a day on DigitalOcean: [log of the last run](https://gist.github.com/Dikhang1112/a233874db4c47b1468837247f3860deb/revisions)

## Screenshot ChatBot answer

`demo.py` uses the required system prompt and searches the same store through the API. The screenshot shows this terminal output instead of AI Studio.

```shell
python demo.py "How do I create a playlist?"
```

![Terminal output of demo.py answering a sample question, with the article URL](Demo_Image.png)



