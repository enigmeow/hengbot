# Claude agent (pretend dog only)

Type requests in your own words. Claude turns them into the 12 commands in `sirius/commands.py`, and you approve each move. It cannot connect to a real dog.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r agent/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/bin/python -m agent
```

What you type, and the pretend dog's state, go to the Claude API and are billed to your API account.

- Only `yes` or `y`, typed after the question, approves a move. Silence for 60 seconds means no.
- Any line containing `stop`, `freeze` or `halt` stops the dog at once, even while Claude is thinking, and ends the request.
- A move that is refused, fails or is stopped ends the request. Nothing is retried.
- Limits for one request: 3 moves and 8 calls to Claude.

| File | Role |
|---|---|
| `dog.py` | The three tools, and every safety rule |
| `brain.py` | The conversation loop and the prompt |
| `claude.py` | The API call. The only file that needs the `anthropic` package |
| `lines.py` | Typed input, and stop |
