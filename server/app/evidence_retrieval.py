"""BGE embeddings and the reciprocal-rank fusion used by Resume Agent Demo."""

import os
import re
from collections import defaultdict
from pathlib import Path
from threading import Lock

BGE_MODEL = "BAAI/bge-small-zh-v1.5"
RAG_DIR = Path(os.environ.get("JOBSEARCH_RAG_DIR", ".rag")).resolve()
_model = None
_model_lock = Lock()


class EmbeddingUnavailable(RuntimeError):
    pass


def embed(texts, *, query=False):
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                path = Path(os.environ.get("RAG_BGE_DIR", RAG_DIR / "bge"))
                if not (path / "model_optimized.onnx").is_file():
                    raise EmbeddingUnavailable("本地 BGE 模型未安装。")
                from fastembed import TextEmbedding
                _model = TextEmbedding(BGE_MODEL, specific_model_path=str(path), threads=2)
    stream = _model.query_embed(texts) if query else _model.embed(texts, batch_size=16)
    return [vector.tolist() for vector in stream]


def chunks(text):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=420, chunk_overlap=70,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
    )
    return splitter.split_text(text)


def keywords(text):
    ascii_words = re.findall(r"[a-z][a-z0-9_.+-]*", text.lower())
    chinese = re.findall(r"[\u3400-\u9fff]+", text)
    return set(ascii_words) | {word[i:i + 2] for word in chinese for i in range(len(word) - 1)}


def coverage_rank(query, passages):
    terms = keywords(query)
    overlaps = [len(terms & keywords(text)) for text in passages]
    return [i for i in sorted(range(len(passages)), key=overlaps.__getitem__, reverse=True) if overlaps[i]]


def rrf_fuse(rankings, k=60):
    """Port of Resume Agent Demo's RRF, distributed under the MIT License."""
    scores = defaultdict(float)
    for ranking in rankings:
        for position, item in enumerate(ranking, 1):
            scores[item] += 1 / (k + position)
    return sorted(scores, key=scores.get, reverse=True)


def rank_resume(query, text, limit=8):
    passages = chunks(text)
    lexical = coverage_rank(query, passages)
    vectors = []
    if len(passages) > 1:
        try:
            query_vector = embed([query], query=True)[0]
            scores = [sum(a * b for a, b in zip(query_vector, v)) for v in embed(passages)]
            vectors = sorted(range(len(passages)), key=scores.__getitem__, reverse=True)
        except EmbeddingUnavailable:
            pass
    ranked = rrf_fuse([lexical, vectors]) or list(range(len(passages)))
    return [{"id":f"E{i + 1}", "text":passages[i]} for i in ranked[:limit]]
