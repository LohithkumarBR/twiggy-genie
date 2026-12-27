"""Per-request LangChain token telemetry. Never logs prompts or credentials."""
from langchain_core.callbacks import BaseCallbackHandler


class UsageTracker(BaseCallbackHandler):
    def __init__(self):
        self.llm_calls = 0
        self.calls_with_usage = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def on_llm_end(self, response, **kwargs):
        self.llm_calls += 1
        # A single LLM invocation may contain multiple generations. Usage
        # is normally attached to the first AIMessage for each input.
        found = False
        for generations in response.generations:
            for generation in generations:
                msg = getattr(generation, "message", None)
                usage = getattr(msg, "usage_metadata", None)
                if usage and "input_tokens" in usage and "output_tokens" in usage:
                    self.input_tokens += usage["input_tokens"]
                    self.output_tokens += usage["output_tokens"]
                    found = True
                    break
        if found:
            self.calls_with_usage += 1

    def snapshot(self):
        return {
            "llm_calls": self.llm_calls,
            "calls_with_usage": self.calls_with_usage,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
        }
