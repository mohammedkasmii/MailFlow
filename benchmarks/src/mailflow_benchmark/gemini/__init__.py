"""Offline Gemini benchmark tooling (Phase 4.5 preparation).

Nothing in this package performs a live call unless a caller explicitly constructs the client with
``allow_live=True`` and an API key from the environment; Phase 4.5 preparation uses mocked transport only.
"""
