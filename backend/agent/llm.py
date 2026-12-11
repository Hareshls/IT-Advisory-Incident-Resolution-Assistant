"""Ollama structured-output helper used for NLU extraction, grading, and query rewriting."""

from langchain_core.runnables import RunnableLambda
from langchain_ollama import ChatOllama
from pydantic import BaseModel

from config import MODEL, OLLAMA_URL


class Details(BaseModel):
    """Structured incident fields extracted from a user message."""
    location: str = ""
    service: str = ""
    symptom: str = ""
    tried_steps: str = ""
    it_related: bool = True


class Grade(BaseModel):
    """Boolean relevance/match judgment returned by the LLM."""
    relevant: bool


def ask(schema, prompt: str):
    """Call Ollama with schema-constrained output and one automatic retry."""
    llm = ChatOllama(
        model=MODEL,
        base_url=OLLAMA_URL,
        temperature=0,
        client_kwargs={"timeout": 120},
    ).with_structured_output(schema)

    def call(_):
        output = llm.invoke(prompt)
        if not isinstance(output, schema):
            raise ValueError("Unexpected LLM response")
        return output

    return RunnableLambda(call).with_retry(stop_after_attempt=2).invoke(None)
