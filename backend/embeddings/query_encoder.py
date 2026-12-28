"""Turn search queries into embeddings with ONNX Runtime.

This runs the same all-MiniLM-L6-v2 model that produced the stored movie
embeddings, without needing PyTorch in the web server.
"""

from __future__ import annotations

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MAX_TOKENS = 256


class QueryEncoder:
    def __init__(self) -> None:
        model_path = hf_hub_download(MODEL_NAME, "onnx/model.onnx", revision=MODEL_REVISION)
        tokenizer_path = hf_hub_download(MODEL_NAME, "tokenizer.json", revision=MODEL_REVISION)

        self.tokenizer = Tokenizer.from_file(tokenizer_path)
        self.tokenizer.enable_truncation(MAX_TOKENS)
        self.tokenizer.no_padding()

        # One thread and no memory arena keep RAM low on small servers
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(
            model_path, options, providers=["CPUExecutionProvider"]
        )

    def encode(self, text: str) -> np.ndarray:
        """Return a normalized embedding of shape (1, 384)."""
        encoding = self.tokenizer.encode(text)
        input_ids = np.array([encoding.ids], dtype=np.int64)
        token_embeddings = self.session.run(
            ["last_hidden_state"],
            {
                "input_ids": input_ids,
                "attention_mask": np.ones_like(input_ids),
                "token_type_ids": np.zeros_like(input_ids),
            },
        )[0]
        embedding = token_embeddings.mean(axis=1)
        return embedding / np.linalg.norm(embedding, axis=1, keepdims=True)
