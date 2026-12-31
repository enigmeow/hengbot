"""The Claude API. The only file that needs the anthropic package."""
import anthropic

from .brain import SYSTEM, ClaudeError
from .dog import TOOLS

MODEL = "claude-opus-5-6"


def connect(**options):
    """Return claude(messages). Credentials come from the environment or `ant auth login`, never from .env."""
    client = anthropic.Anthropic(**{"timeout": 60, **options})

    def claude(messages):
        try:
            return client.messages.create(
                model=MODEL, max_tokens=16000, system=SYSTEM, tools=TOOLS, messages=messages,
                tool_choice={"type": "auto", "disable_parallel_tool_use": True},
                output_config={"effort": "medium"}, cache_control={"type": "ephemeral"})
        except TypeError as exc:  # how the library reports having no credentials at all
            if "authentication" not in str(exc):
                raise
            raise ClaudeError("you are not signed in to the API. See agent/README.md") from exc
        except anthropic.AuthenticationError as exc:
            raise ClaudeError("the API did not accept your sign-in or key") from exc
        except anthropic.RateLimitError as exc:
            raise ClaudeError("too many requests just now, try again later") from exc
        except anthropic.APIStatusError as exc:
            raise ClaudeError(f"the API answered with error {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise ClaudeError("could not connect to the API") from exc
    return claude
