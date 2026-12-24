import os
import json
from datetime import date

from dotenv import load_dotenv
from groq import Groq, BadRequestError
from tavily import TavilyClient

# Read the keys from .env (override replaces old keys saved in Windows)
load_dotenv(override=True)

llm = Groq(max_retries=5)  # waits and retries on rate limits
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
MODEL = "openai/gpt-oss-20b"
MAX_STEPS = 6  # tool rounds before the agent must answer


def web_search(query):
    data = tavily.search(query=query, max_results=3)
    results = [
        {"title": r["title"], "url": r["url"], "content": r["content"][:400]}
        for r in data["results"]
    ]
    return json.dumps(results)


def read_page(url):
    data = tavily.extract(urls=[url])
    if not data["results"]:
        return "Could not read this page."
    return data["results"][0]["raw_content"][:1500]


def save_report(filename, content):
    name = os.path.basename(filename)
    if not name.endswith(".md"):
        name += ".md"
    with open(name, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Saved to {name}"


def ask_user(question):
    return input(f"\nAgent asks: {question}\nYou: ")


FUNCTIONS = {
    "web_search": web_search,
    "read_page": read_page,
    "save_report": save_report,
    "ask_user": ask_user,
}


def make_tool(name, description, params):
    return {"type": "function", "function": {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {p: {"type": "string"} for p in params},
            "required": params
        }
    }}


tools = [
    make_tool("web_search", "Search the web for current information", ["query"]),
    make_tool("read_page", "Read the text of a web page from its URL", ["url"]),
    make_tool("save_report", "Save a Markdown report to a file", ["filename", "content"]),
    make_tool("ask_user", "Ask the user to clarify an unclear request", ["question"]),
]

messages = [{"role": "system", "content": (
    f"Today is {date.today()}. You are a research assistant. "
    "If a request is ambiguous, use ask_user. "
    "Be quick: search once or twice, read at most one page, then answer. "
    "Structure research answers as: Title, Summary, Key Findings, "
    "Limitations, References. Keep them under 300 words. "
    "Use save_report only if the user asks to save. "
    "Cite only URLs you got from your tools."
)}]


def ask_llm(messages):
    """Call the model, retrying if it writes a broken tool call."""
    for attempt in range(3):
        try:
            return llm.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=tools,
                temperature=0.2,
                reasoning_effort="low"  # less thinking, faster replies
            ).choices[0].message
        except BadRequestError as e:
            if "tool_use_failed" not in str(e):
                raise
            print("Bad tool call, retrying...")
    raise RuntimeError("The model failed 3 times. Try rephrasing.")


def run_tool(call):
    """Run one tool. Errors go back to the model instead of crashing."""
    try:
        args = json.loads(call.function.arguments)
        return FUNCTIONS[call.function.name](**args)
    except Exception as e:
        return f"Tool error: {e}"


def final_answer(messages):
    """Out of steps: write the answer from the notes, with no tools."""
    questions = [m["content"] for m in messages if m["role"] == "user"]
    notes = [m["content"][:800] for m in messages if m["role"] == "tool"]
    prompt = (f"Questions so far: {questions[-3:]}\n\nResearch notes:\n"
              + "\n".join(notes[-5:])
              + "\n\nAnswer the latest question briefly. Cite only URLs "
                "from the notes, and say what is missing.")
    reply = llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        reasoning_effort="low"
    )
    return reply.choices[0].message.content


def run_agent(messages, web_mode=False, log=print):
    """The agent loop. Returns the final answer (or a question, in web mode)."""
    for step in range(MAX_STEPS):
        msg = ask_llm(messages)

        if not msg.tool_calls:
            answer = msg.content or ""
            break

        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [c.model_dump() for c in msg.tool_calls]
        })
        question = None
        for call in msg.tool_calls:
            log(f"Using {call.function.name}...")
            if web_mode and call.function.name == "ask_user":
                # A web page can't use input(), so show the question instead
                try:
                    question = json.loads(call.function.arguments)["question"]
                    result = "Question shown. The reply comes next."
                except Exception as e:
                    result = f"Tool error: {e}"
            else:
                result = run_tool(call)
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result
            })
        if question:
            answer = question
            break
    else:
        answer = final_answer(messages)

    messages.append({"role": "assistant", "content": answer})

    # Shorten old tool results to stay within the token limit
    for m in messages:
        if m["role"] == "tool":
            m["content"] = m["content"][:300]
    return answer


# Terminal mode: runs only with "python agent.py"s
if __name__ == "__main__":
    while True:
        question = input("\nQuestion (or 'exit'): ").strip()
        if question.lower() == "exit":
            break
        if question:
            messages.append({"role": "user", "content": question})
            print("\n" + run_agent(messages))
