from groq import Groq
from backend.config import settings

client = Groq(api_key=settings.GROQ_API_KEY)


def build_prompt(query: str, chunks: list[dict]) -> str:
    context_parts = []
    for i, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"[Source {i} | File: {chunk['filename']} | Page: {chunk['page']}]\n{chunk['text']}"
        )
    context = "\n\n".join(context_parts)

    return f"""You are a knowledgeable assistant that gives thorough, well-structured answers based on the provided document context.

CONTEXT:
{context}

INSTRUCTIONS:
- Answer using ONLY the context above. Be detailed and elaborate — explain concepts fully, include relevant examples or data from the documents, and use bullet points or sections where helpful.
- At the end, add a "Sources:" section listing which sources you used (e.g., Source 1 - filename.pdf, Page 3).
- If the answer is not found in the context, say "I could not find relevant information in the uploaded documents."

QUESTION: {query}

ANSWER:"""


def generate_answer(query: str, chunks: list[dict]) -> str:
    prompt = build_prompt(query, chunks)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=4096,
    )
    return response.choices[0].message.content.strip()
