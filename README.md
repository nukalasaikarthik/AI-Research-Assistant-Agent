# AI Research Assistant Agent

An AI agent that searches the web, reads pages and writes short, structured research answers with source links. The model decides which tool to use and when.

**Live demo:https://ai-research-assistant-agent-pyvaojwisv28xtpsxeus4g.streamlit.app

## Features

- Tool calling with four tools
- Iterative reasoning in a loop, limited to 6 tool rounds
- Asks a question when a request is unclear
- Remembers the conversation, so follow-up questions work
- Structured answers: Title, Summary, Key Findings, Limitations, References
- Web interface and terminal mode

## Tools

| Tool | What it does |
|---|---|
| `web_search` | Searches the web using Tavily |
| `read_page` | Gets the text of a web page |
| `save_report` | Saves a Markdown report when asked |
| `ask_user` | Asks the user to clarify |

## How it works

1. The user asks a question.
2. The model either calls a tool or answers.
3. The tool result goes back to the model.
4. This repeats until the model answers. At the step limit, it answers from the notes collected so far.

There is no fixed order of tools.

## Tech stack

Python, Groq API (`openai/gpt-oss-20b`), Tavily API and Streamlit.

## Run locally

1. Clone this repository and open its folder.
2. Install the libraries:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file with your own keys:

   ```
   GROQ_API_KEY=your_groq_key
   TAVILY_API_KEY=your_tavily_key
   ```

4. Start the web app:

   ```bash
   python -m streamlit run app.py
   ```

   Or use the terminal version:

   ```bash
   python agent.py
   ```

## Example questions

- `Tell me about Apple`
- `What are the latest developments in solar batteries?`
- `Explain the first finding in more detail`

## Limitations

- Free API tiers have rate limits, so answers can be slow or fail.
- Only part of each page is read, to save tokens.
- Citations are written by the model, so check important claims against the sources.
- On the hosted app, saved report files are temporary. Use the download button.

## Project files

- `agent.py`: tools and agent loop
- `app.py`: Streamlit interface
- `requirements.txt`: libraries
