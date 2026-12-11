# Assignment 3: Prompting Techniques

## K-shot prompting

**Final prompt:**

```text
You are a support-ticket classifier for an online store.

Classify each customer message into exactly one of these labels:
billing, shipping, returns, technical

Examples:
Customer: "I was charged twice for my purchase."
Label: billing

Customer: "My order has not arrived and tracking has not updated."
Label: shipping

Customer: "Please help me return this item and get a refund."
Label: returns

Customer: "The website crashes whenever I open the checkout page."
Label: technical

Return only the label in lowercase, with no explanation or punctuation.
```

**Sample input:** `My card was charged twice for order 4412.`

**Sample output:** `billing`

**What I learned:** Labeled examples gave the model a clear output format and consistent category boundaries, producing 4/4 correct classifications.

## Chain-of-thought prompting

**Final prompt:**

```text
Use the refund policy to determine whether the order is eligible.

Reason through the case step by step:
1. Check whether the purchase is within 30 days.
2. Check whether the item is unused and in original condition.
3. Check whether the item is final sale.
4. Decide YES only when all three requirements are satisfied.

Show concise reasoning, then end with the final line exactly:
DECISION: YES
or
DECISION: NO
```

**Sample input:** `Bought 5 days ago but it was a final-sale item.`

**Sample output:**

```text
DECISION: NO
```

**What I learned:** Asking for explicit intermediate checks made the model apply each policy rule, while an exact final format made the result reliably machine-checkable.

## Tool calling

**Final prompt:**

```text
When the customer asks about an order, find the order ID in their message and call get_order_status with that ID.
Do not answer about the order status until the tool result is available.
After the tool call, respond briefly using the returned status.
```

**Tool description:** `Look up the current status of an order by its order ID.`

**Tool parameter description:** `The order ID found in the customer's message, such as 4412.`

**Sample input:** `Hi, can you check on order 4412 for me?`

**Sample output:** The model called `get_order_status(order_id="4412")`; the tool returned `shipped, arriving Friday`.

**What I learned:** A clear tool description and required parameter schema helped the model decide when to use external information instead of guessing.

## Retrieval-augmented generation

**Final prompt:**

```text
Answer the customer's question using only the provided Context.
Do not use outside knowledge or invent facts. If the Context does not contain the answer,
reply exactly: "I don't know. The available help-center context does not contain that information."
Keep the answer concise.
```

**Retriever:** The RAG retriever scores each help-center chunk by keyword overlap with the question and returns the three highest-scoring chunks.

**Sample input:** `Do you ship internationally?`

**Sample output:** `yes, we do ship internationally.`

**Unanswerable sample input:** `What's your CEO's home address?`

**Unanswerable sample output:** `i don't know. the available help-center context does not contain that information`

**What I learned:** Retrieval limited the model to relevant source text, and an explicit refusal instruction reduced unsupported answers.

## Closing reflection

Across these four techniques, I learned that LLMs are strong at following well-defined formats and selecting a likely answer from examples or context. They become less reliable when the desired behavior depends on hidden rules, precise structure, external data, or unknown information. Scaffolding such as examples, ordered reasoning checks, tool schemas, retrieved context, and explicit refusal rules gives the model the information and constraints needed to produce consistent, grounded outputs.
