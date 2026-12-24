# Chatbot-HomeTest
The experimental AI chatbot project establishes a supervised, automated data-scraping process designed for learning and knowledge reinforcement.

The program runs once. It downloads every published article from internet, converts each one to Markdown, and syncs the files with a Gemini File Search: it uploads new and changed articles, skips unchanged ones, and deletes articles that are gone from the site. It exits with 0 on success and 1 on failure.

The first run with a new key uploads about 400 articles one at a time and can take up to an hour. Later runs upload only the changes and usually take under a minute. After a failed run, run it again: it continues from what is already in the store.

## Setup

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it. The commands below work only while it is running.
2. Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
3. Clone the repository and build the image:

```shell
git clone https://github.com/Dikhang1112/Chatbot-HomeTest.git
cd Chatbot-HomeTest
docker build -t main.py .
```

### Set up the `.env` file

1. Create the file .env

2. Open `.env` and fill in the values, without quotes or spaces around `=`:

```
API_KEY=your-gemini-api-key
GIST_ID=your-gist-id
GIST_TOKEN=your-github-token
```

- `API_KEY` is required.
- `GIST_ID` and `GIST_TOKEN` are optional and only add a line to a public run log. `GIST_ID` is the last part of the URL of your own gist, which must contain a file named `runs.log`. `GIST_TOKEN` is a GitHub token with only the `gist` permission.

Never commit `.env`. It is listed in `.gitignore`.

## How to run locally

```shell
docker run -e API_KEY=your-gemini-api-key main.py
```

Or read all values from the `.env` file, which also writes to the run log if the gist values are set:

```shell
docker run --env-file .env main.py
```

Run the offline tests, which need no key:

```shell
docker run --rm main.py python -m pytest -q
```

## Chunking strategy

- Each chunk holds up to 300 words, and 30 words overlap with the next chunk. On the 399 articles, 95% of sections fit in one chunk, so most steps stay together. Smaller chunks split more sections, and larger ones mix more topics.
- The `Article URL:` line is repeated under every heading, so about 95% of chunks carry the link that the assistant must cite.
- Gemini does not return the number of chunks, so the log shows an estimate based on the word count.

## Daily job logs

The job runs once a day at about 07:07 Vietnam time (00:07 UTC) on GitHub Actions, which builds the Dockerfile and runs the container once.

- [Run log](https://gist.github.com/Dikhang1112/a233874db4c47b1468837247f3860deb): one line per run with the added, updated, skipped and deleted counts
- [Workflow runs](https://github.com/Dikhang1112/Chatbot-HomeTest/actions/workflows/daily.yml)

## Screenshot ChatBot answer

`demo.py` uses the required system prompt and searches the same store through the API. The screenshot shows this terminal output instead of AI Studio.

```shell
docker run --rm -e API_KEY=your-gemini-api-key main.py python demo.py "How do I create a playlist?"
```

![Terminal output of demo.py answering a sample question, with the article URL](Demo_Image.png)