from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np


class LocalVectorStore:
    """Simple on-disk vector store backed by NumPy arrays and JSON metadata."""

    def __init__(self, path: Path | str):
        self.base_path = Path(path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.embedding_path = self.base_path / "embeddings.npy"
        self.metadata_path = self.base_path / "metadata.json"
        self.manifest_path = self.base_path / "manifest.json"

        self._embeddings: Optional[np.ndarray] = None
        self._metadata: List[Dict] = []
        self._dim: Optional[int] = None
        self._load()

    # ------------------------------------------------------------------
    def _load(self) -> None:
        if self.embedding_path.exists():
            data = np.load(self.embedding_path, allow_pickle=False)
            if data.ndim == 1:
                data = data.reshape(1, -1)
            self._embeddings = data.astype(np.float32, copy=False)
            self._dim = self._embeddings.shape[1]
        else:
            self._embeddings = None
            self._dim = None

        if self.metadata_path.exists():
            with self.metadata_path.open("r", encoding="utf-8") as fh:
                self._metadata = json.load(fh)
        else:
            self._metadata = []

    # ------------------------------------------------------------------
    @property
    def count(self) -> int:
        return len(self._metadata)

    # ------------------------------------------------------------------
    def add_embeddings(
        self,
        embeddings: Sequence[Sequence[float]],
        metadatas: Sequence[Dict],
    ) -> None:
        if len(embeddings) != len(metadatas):
            raise ValueError("embeddings and metadatas must have equal length")
        if not embeddings:
            return

        new_emb = np.asarray(embeddings, dtype=np.float32)
        if new_emb.ndim != 2:
            raise ValueError("embeddings must be a 2D array")

        if self._embeddings is None:
            self._embeddings = new_emb
            self._dim = new_emb.shape[1]
        else:
            if new_emb.shape[1] != self._dim:
                raise ValueError("embedding dimension mismatch")
            self._embeddings = np.vstack([self._embeddings, new_emb])

        self._metadata.extend(metadatas)
        self._persist()

    # ------------------------------------------------------------------
    def overwrite(
        self,
        embeddings: Sequence[Sequence[float]],
        metadatas: Sequence[Dict],
    ) -> None:
        """Replace existing data with the supplied embeddings/metadata."""
        if len(embeddings) != len(metadatas):
            raise ValueError("embeddings and metadatas must have equal length")
        new_emb = np.asarray(embeddings, dtype=np.float32)
        if new_emb.size == 0:
            self._embeddings = None
            self._metadata = []
            self._dim = None
        else:
            if new_emb.ndim != 2:
                raise ValueError("embeddings must be 2D")
            self._embeddings = new_emb
            self._dim = new_emb.shape[1]
            self._metadata = list(metadatas)
        self._persist()

    # ------------------------------------------------------------------
    def similarity_search(
        self,
        embedding: Sequence[float],
        top_k: int = 4,
        score_threshold: float = 0.0,
    ) -> List[Tuple[Dict, float]]:
        if self._embeddings is None or self._dim is None or self.count == 0:
            return []

        query = np.asarray(embedding, dtype=np.float32)
        if query.shape[0] != self._dim:
            raise ValueError("Query embedding dimension mismatch")

        # Normalize for cosine similarity
        query_norm = query / (np.linalg.norm(query) + 1e-8)
        emb_norms = np.linalg.norm(self._embeddings, axis=1, keepdims=True)
        emb_norms[emb_norms == 0.0] = 1.0
        normalized = self._embeddings / emb_norms
        scores = normalized @ query_norm

        top_k = max(top_k, 1)
        idxs = np.argsort(scores)[::-1]
        results: List[Tuple[Dict, float]] = []
        for idx in idxs[: top_k * 2]:  # inspect a little deeper for thresholding
            score = float(scores[idx])
            if score < score_threshold:
                continue
            metadata = self._metadata[idx]
            results.append((metadata, score))
            if len(results) >= top_k:
                break
        return results

    # ------------------------------------------------------------------
    def dump(self) -> Tuple[np.ndarray, List[Dict]]:
        if self._embeddings is None or self._dim is None or self.count == 0:
            return np.empty((0, 0), dtype=np.float32), []
        return self._embeddings.copy(), list(self._metadata)

    # ------------------------------------------------------------------
    def _persist(self) -> None:
        if self._embeddings is None or self.count == 0:
            if self.embedding_path.exists():
                self.embedding_path.unlink()
            if self.metadata_path.exists():
                self.metadata_path.unlink()
            return

        np.save(self.embedding_path, self._embeddings.astype(np.float32))
        with self.metadata_path.open("w", encoding="utf-8") as fh:
            json.dump(self._metadata, fh, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    def load_manifest(self) -> Dict[str, Dict]:
        if not self.manifest_path.exists():
            return {}
        with self.manifest_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def save_manifest(self, manifest: Dict[str, Dict]) -> None:
        with self.manifest_path.open("w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=2)


__all__ = ["LocalVectorStore"]
