# Week 3 — Prompting Techniques

## 1. K-Shot Prompting

**Final Prompt:**

You are a customer support ticket classifier for an online store.

Classify each customer message into exactly one of these categories: billing, shipping, returns, technical, other.

Use labeled examples to understand each category:
- "I was charged twice for my order." → billing
- "My package has not arrived yet." → shipping
- "I want to return this product and get a refund." → returns
- "The website keeps showing an error when I log in." → technical
- "Do you offer gift wrapping?" → other

Choose the category that best matches the customer's main issue. Output only one lowercase category without explanation or punctuation.

**Sample Input:**  
"My card was charged twice for order 4412."

**Sample Output:**  
billing

**What I learned:**  
K-shot prompting helps the model understand a task by providing examples of correct inputs and outputs.

## 2. Chain-of-Thought Prompting

**Final Prompt:**

You are a customer support refund eligibility assistant.

Analyze the customer's order step by step using the refund policy.

Check these three conditions:
1. Was the purchase made within the last 30 days?
2. Is the item unused and in its original condition?
3. Is the item NOT a final-sale item?

A refund is allowed only if all three conditions are satisfied.

Reason carefully through each condition before making your decision. If any condition fails, the refund must be rejected.

Your response must contain a short explanation of your reasoning. The final line must be exactly one of:
DECISION: YES
DECISION: NO

Never write anything after the final decision line.

**Sample Input:**  
"Bought 10 days ago, unused, not final sale."

**Sample Output:**  
DECISION: YES

**What I learned:**  
Chain-of-thought prompting encourages the model to consider multiple conditions before producing a final decision.

## 3. Tool Calling

**Tool Description:**  
Look up the current status of a customer's order using its order ID.

**Parameter:**  
order_id — The exact order ID provided by the customer.

**Final System Prompt:**

You are a customer support assistant. Whenever a customer asks about an order, you MUST call get_order_status. Extract the exact order ID from the customer's message. Pass that ID to the tool as order_id. Never guess the order status. Use the tool result to answer clearly and politely.

**Sample Input:**  
"Hi, can you check on order 4412 for me?"

**Sample Output:**  
Tool called with order_id: 4412  
Tool result: shipped, arriving Friday

**What I learned:**  
Tool calling allows an LLM to use external functions and retrieve information instead of guessing.

## 4. Retrieval-Augmented Generation (RAG)

**Final Retriever:**  
The retriever uses simple keyword overlap to find relevant help-center text. It removes common stop words, scores each text chunk, and returns up to three relevant chunks.

**Final System Prompt:**

You are a helpful customer support assistant.

Answer the customer's question using ONLY the provided context.

Rules:
- Do not use outside knowledge.
- Do not invent or assume information.
- If the context contains the answer, respond clearly and politely.
- If the answer is not explicitly available in the context, say: "I don't know based on the available information."
- Never guess or provide information that is not in the context.

**Sample Input:**  
"How long do I have to return an item?"

**Sample Output:**  
The return period is 30 days.

**What I learned:**  
RAG provides relevant external information to the model and helps reduce unsupported answers.

## Conclusion

LLMs are good at structured tasks when they receive clear instructions, examples, and a defined output format. K-shot prompting improves classification, while chain-of-thought prompting helps with decisions involving multiple conditions. Tool calling allows models to interact with external functions, and RAG helps them answer using specific documents. However, LLMs can still make mistakes or generate unsupported information. Therefore, they need scaffolding such as validation rules, tools, retrieval systems, and clear prompts to make their outputs more reliable.