import re
from datetime import date

ACTION_WORDS = ("should", "must", "need to", "needs to", "assigned to", "will")

def extract_action_sentences(notes):
    """Simple rule-based NLP starter: returns sentences containing action cues."""
    sentences = re.split(r"(?<=[.!?])\s+", (notes or "").strip())
    found = []
    for sentence in sentences:
        clean = sentence.strip()
        if clean and any(word in clean.lower() for word in ACTION_WORDS):
            found.append(clean.rstrip(".!?"))
    return found

def predict_task_risk(deadline, status):
    if status == "Completed":
        return "Completed", "No follow-up required; this task is complete."
    days_left = (deadline - date.today()).days
    if days_left < 0:
        return "Overdue", "Contact the assignee, review blockers, and agree a revised deadline."
    if days_left <= 1:
        return "High", "Check progress today and confirm whether the task can be completed on time."
    if days_left <= 3:
        return "Medium", "Send a reminder and verify the remaining work."
    return "Low", "Continue normal monitoring."
