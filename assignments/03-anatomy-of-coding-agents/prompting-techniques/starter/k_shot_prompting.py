"""K-shot prompting — ticket classification.

Task: classify a customer message into one of: billing, shipping, returns,
technical, other. Use in-context EXAMPLES (k-shot) so the model outputs exactly the
label, lowercase, with no extra text.

Only edit YOUR_SYSTEM_PROMPT.
Run:  python k_shot_prompting.py
"""
from ollama import chat

MODEL = "llama3.1:8b"
NUM_RUNS = 5

# TODO: Fill this in! Include a few labeled examples (k-shot) in the system prompt.
YOUR_SYSTEM_PROMPT = """
You are a customer support ticket classifier for an online store.

Classify each customer message into exactly one of these categories:
billing, shipping, returns, technical, other.

Use the following examples:

Message: "I was charged twice for my order."
Category: billing

Message: "My package has not arrived yet."
Category: shipping

Message: "I want to return this product and get a refund."
Category: returns

Message: "The website keeps showing an error when I log in."
Category: technical

Message: "Do you offer gift wrapping?"
Category: other

Rules:
- Choose the category that best matches the customer's main issue.
- Use "other" if the message does not fit the four specific categories.
- Output only one category.
- Use lowercase.
- Do not explain your answer.
- Do not include punctuation or extra text.
"""

CASES = [
    ("My card was charged twice for order 4412.", "billing"),
    ("Where is my package? It's been two weeks.", "shipping"),
    ("I want to send the shoes back for a refund.", "returns"),
    ("The app crashes every time I open my cart.", "technical"),
]


def classify(system_prompt: str, message: str) -> str:
    resp = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ],
        options={"temperature": 0.0},
    )
    return resp.message.content.strip().lower()


def run() -> bool:
    passed = 0
    for message, expected in CASES:
        got = classify(YOUR_SYSTEM_PROMPT, message)
        ok = got == expected
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {message!r} -> got {got!r}, expected {expected!r}")
    print(f"{passed}/{len(CASES)} correct")
    return passed == len(CASES)


if __name__ == "__main__":
    run()
