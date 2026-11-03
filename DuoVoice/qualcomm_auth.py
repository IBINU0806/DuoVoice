import os
from pathlib import Path
from typing import Any


TOKEN_ENV_VAR = "QUALCOMM_AI_HUB_API_TOKEN"


def create_ai_hub_client(token: str | None = None):
    """Use an ephemeral SDK client; never write a supplied token to disk."""
    import qai_hub as hub
    token = (token or os.environ.get(TOKEN_ENV_VAR, "")).strip()
    if token:
        return hub.Client(config=hub.ClientConfig(token, verbose=False))
    return hub.Client()


def configure_ai_hub(hub_module: Any) -> None:
    token = os.environ.get(TOKEN_ENV_VAR, "").strip()
    if token:
        hub_module.set_session_token(token)
        return
    if (Path.home() / ".qai_hub" / "client.ini").exists():
        return
    raise RuntimeError(
        f"Missing secure Qualcomm credentials. Configure ~/.qai_hub/client.ini or set {TOKEN_ENV_VAR}."
    )
