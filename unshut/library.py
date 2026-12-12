"""Unshut library: open a pack file and search it by meaning, offline. No server, no key, no PyTorch.
The question reader is the small ONNX model the pack was built with (downloaded once from Hugging Face, then cached),
run with onnxruntime; pooling and normalisation match the pack builder."""
from __future__ import annotations
import os, re
import numpy as np
from .reader import Pack

LIBS = 'Rapscallion123/unshut-libraries'    # Hugging Face dataset holding Unshut libraries and our phone/CPU readers
MODELS = {  # pack manifest model -> where the reader lives and how it is used
    'Snowflake/snowflake-arctic-embed-xs': dict(repo='Snowflake/snowflake-arctic-embed-xs', repo_type='model', onnx='onnx/model_quantized.onnx',
        tok_repo='Snowflake/snowflake-arctic-embed-xs', query='Represent this sentence for searching relevant passages: ', doc='', pool='cls'),
    # our own export: pooling, 1024-number cut and normalising are inside the graph (output is the final vector)
    'voyageai/voyage-4-nano': dict(repo=LIBS, repo_type='dataset', onnx='models/voyage-4-nano/qreader_q4.onnx',
        tok_repo='voyageai/voyage-4-nano', query='Represent the query for retrieving supporting documents: ',
        doc='Represent the document for retrieval: ', pool='none'),
}

class QuestionReader:
    def __init__(self, model_name: str, local_dir: str | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        m = MODELS[model_name]; self.prefix, self.doc_prefix, self.pool = m['query'], m['doc'], m['pool']
        name = os.path.basename(m['onnx'])
        if local_dir and (os.path.exists(os.path.join(local_dir, m['onnx'])) or os.path.exists(os.path.join(local_dir, name))):
            onnx_path = os.path.join(local_dir, m['onnx']) if os.path.exists(os.path.join(local_dir, m['onnx'])) else os.path.join(local_dir, name)
            tok_path = os.path.join(local_dir, 'tokenizer.json')
        else:
            from huggingface_hub import hf_hub_download
            onnx_path = hf_hub_download(m['repo'], m['onnx'], repo_type=m['repo_type'])
            tok_path = hf_hub_download(m['tok_repo'], 'tokenizer.json')
        so = ort.SessionOptions(); so.intra_op_num_threads = max(1, (os.cpu_count() or 2) // 2)
        self.sess = ort.InferenceSession(onnx_path, so, providers=['CPUExecutionProvider'])
        self.tok = Tokenizer.from_file(tok_path); self.tok.enable_truncation(512); self.tok.no_padding()
        self.inputs = [i.name for i in self.sess.get_inputs()]

    def _run(self, texts: list[str]) -> np.ndarray:
        if self.pool == 'none':                       # graph already pools; run one text at a time (no padding issues)
            out = []
            for t in texts:
                ids = np.array([self.tok.encode(t).ids], np.int64)
                out.append(self.sess.run(None, {'input_ids': ids, 'attention_mask': np.ones_like(ids)})[0][0])
            return np.array(out, np.float32)
        encs = self.tok.encode_batch(texts); L = max(len(e.ids) for e in encs)
        ids = np.zeros((len(encs), L), np.int64); mask = np.zeros_like(ids)
        for i, e in enumerate(encs): ids[i, :len(e.ids)] = e.ids; mask[i, :len(e.ids)] = 1
        feed = {'input_ids': ids, 'attention_mask': mask}
        if 'token_type_ids' in self.inputs: feed['token_type_ids'] = np.zeros_like(ids)
        h = self.sess.run(None, feed)[0]
        v = h[:, 0] if self.pool == 'cls' else (h * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        return (v / np.linalg.norm(v, axis=1, keepdims=True)).astype(np.float32)

    @property
    def dim(self) -> int:
        return int(self._run(['x']).shape[1])

    def embed_docs(self, texts: list[str]) -> np.ndarray:
        """Passages to store in a library (with the model's document prompt, if it has one)."""
        return self._run([self.doc_prefix + t for t in texts])

    def __call__(self, question: str) -> np.ndarray:
        return self._run([self.prefix + question])[0]

# Below this best score a library usually has no passage that answers the question ("no strong match"), per model.
STRONG = {'voyageai/voyage-4-nano': 0.45, 'Snowflake/snowflake-arctic-embed-xs': 0.665}

def pack_model(manifest: dict, dims: int | None) -> str:
    """The question model a library was built with. Some 2026 Wikipedia libraries name the older model in their manifest
    but carry 1024-number vectors, which only voyage-4-nano makes, so the vector size decides."""
    name = manifest.get('model', 'Snowflake/snowflake-arctic-embed-xs')
    if dims == 1024: return 'voyageai/voyage-4-nano'
    if dims == 384: return 'Snowflake/snowflake-arctic-embed-xs'
    return name if name in MODELS else 'Snowflake/snowflake-arctic-embed-xs'

class Library:
    """lib = Library('wiki.pack'); lib.search('how do vaccines work')"""
    def __init__(self, path: str, model_dir: str | None = None):
        from .plain import is_plain, PlainPack
        self.path = path; self.pack = PlainPack(path) if is_plain(path) else Pack(path); self.manifest = self.pack.manifest
        dims = getattr(self.pack, 'm', {}).get('d') if hasattr(self.pack, 'm') else getattr(self.pack, 'd', None)
        self.model = pack_model(self.manifest, dims)
        self.reader = QuestionReader(self.model, model_dir)
        self.strong_score = STRONG.get(self.model, 0.5)

    def search(self, question: str, k: int = 5) -> list[dict]:
        """Up to k real passages, best first. Each has title, section, source, licence, date, score, text, passage_id and
        strong (True when the score clears this library's no-strong-match line)."""
        v = self.reader(question); out = []
        for pid, score, head, text in self.pack.search(v, question, topk=k):
            parts = (head.split(' | ') + [''] * 5)[:5]
            out.append({'title': parts[0], 'section': parts[1], 'source': parts[2], 'licence': parts[3], 'date': parts[4],
                        'score': round(float(score), 3), 'strong': bool(score >= self.strong_score), 'text': text,
                        'passage_id': int(pid)})
        return out

    def info(self) -> dict:
        m = self.manifest
        return {'name': m.get('name'), 'built': m.get('built'), 'passages': m.get('passages'), 'model': self.model,
                'file_bytes': os.path.getsize(self.path)}
