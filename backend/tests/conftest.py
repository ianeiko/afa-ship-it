"""Tests send no traces, even when backend/.env turns LangSmith on."""

import os

os.environ["LANGSMITH_TRACING"] = "false"
