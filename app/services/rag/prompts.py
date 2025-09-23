from __future__ import annotations

from typing import Dict, Iterable, List

PROMPT_HEADER = """You are an expert German language tutor. Use the provided context to answer the learner's question accurately.\nIf the context does not contain the answer, state that you do not have enough information.\nAlways cite the source for each fact using [source_name, location] notation.\n"""


def format_context(chunks: Iterable[Dict[str, str]]) -> str:
    lines: List[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        metadata = chunk.get('metadata', {})
        source = metadata.get('source_name') or metadata.get('source_path') or f'chunk-{idx}'
        location = metadata.get('page') or metadata.get('section_index')
        location_str = f" page {location}" if location else ""
        lines.append(f"[{idx}] Source: {source}{location_str}\n{chunk.get('content', '')}\n")
    return "\n".join(lines)


def build_prompt(question: str, chunks: List[Dict]) -> str:
    context_block = format_context(chunks)
    return (
        f"{PROMPT_HEADER}\n"
        f"Question: {question}\n\n"
        f"Context:\n{context_block}\n"
        'Respond with a concise explanation followed by a bullet list of key takeaways.'
    )

__all__ = ['build_prompt']
