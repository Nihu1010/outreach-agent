"""Run the Outreach Agent on Modal.

Step 1: one contact, run remotely on Modal.
  modal run modal_app.py --contact-id C01
"""
import csv
from dataclasses import asdict

import modal

app = modal.App("outreach-agent")

# Container image: same dependencies as the Streamlit app, plus the agent code and data folder.
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install_from_requirements("requirements.txt")
    .add_local_python_source("agent", "tracing")
    .add_local_dir("data", remote_path="/root/data")
)


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("outreach-keys")],  # GROQ_API_KEY, TAVILY_API_KEY
    timeout=300,
)
def draft(contact: dict, topic: str = "cleanroom operations", sender: str = "Niharika Ahirekar") -> dict:
    """Research one contact and draft the email, inside a Modal container."""
    from agent import run_contact

    return asdict(run_contact(contact, topic, sender))


@app.local_entrypoint()
def main(contact_id: str = "C01"):
    with open("data/contacts_sample.csv", newline="") as f:
        contacts = {row["contact_id"]: row for row in csv.DictReader(f)}

    result = draft.remote(contacts[contact_id])

    if result["message"]:
        print("Agent stopped:", result["message"])
    else:
        print("Subject:", result["subject"])
        print(result["body"])
    if result["warnings"]:
        print("Rule warnings:", result["warnings"])
