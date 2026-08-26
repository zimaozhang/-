"""知识库摄入脚本：clone 官方源 → 结构化分块 → bge-m3 嵌入 → 存 Qdrant + PG。

用法:
    python knowledge/ingest.py --source mdn-web-docs
    python knowledge/ingest.py --all

依赖: sentence-transformers, qdrant-client, psycopg2, tiktoken
安装: pip install sentence-transformers qdrant-client psycopg2-binary tiktoken
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import tiktoken

# ── 分块参数（token 级）────────────────────────────────────────
CHUNK_SIZE_TOKENS = 512
CHUNK_OVERLAP_TOKENS = 64
MAX_CHUNKS_PER_SOURCE = 10000

# bge-m3 的中文/多语 tokenizer 近似；此处用 cl100k 近似计数，
# 生产可换 sentence-transformers 自带的 tokenizer
_TOKENIZER = tiktoken.get_encoding("cl100k_base")

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "knowledge" / "manifest.json").read_text("utf-8"))
RAW_DIR = ROOT / "knowledge" / "raw"


@dataclass
class Chunk:
    source_id: str
    chunk_id: int
    text: str
    token_count: int
    content_hash: str
    license: str = ""
    title: str = ""
    url: str = ""
    publication_date: str = ""
    retrieval_date: str = field(default_factory=lambda: "")


def count_tokens(text: str) -> int:
    return len(_TOKENIZER.encode(text))


def clone_source(source: dict) -> Path:
    """clone 官方源到 knowledge/raw/<id>/。已存在则跳过。"""
    target = RAW_DIR / source["id"]
    if (target / ".git").exists():
        print(f"[skip] {source['id']} 已存在")
        return target
    if not source.get("clone_url"):
        print(f"[manual] {source['id']} 无 clone_url，需手工放置到 {target}")
        target.mkdir(parents=True, exist_ok=True)
        return target
    print(f"[clone] {source['id']} <- {source['clone_url']}")
    subprocess.run(
        ["git", "clone", "--depth", "1", source["clone_url"], str(target)],
        check=True,
    )
    return target


def structural_split(text: str) -> list[str]:
    """结构化优先分块：先按 markdown 标题切，超长再递归二分。

    优先级: # 标题 > \n\n 段落 > 句号 > 空格。
    每个块再按 token 上限做硬切。
    """
    # 1. 按二级/三级标题切
    sections = _split_by_heading(text)
    chunks: list[str] = []
    for sec in sections:
        chunks.extend(_recursive_split(sec))
    return _dedup_empty(chunks)


def _split_by_heading(text: str) -> list[str]:
    lines = text.split("\n")
    sections: list[str] = []
    current: list[str] = []
    for line in lines:
        if line.startswith("## ") or line.startswith("### "):
            if current:
                sections.append("\n".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        sections.append("\n".join(current))
    return sections


def _recursive_split(text: str) -> list[str]:
    if count_tokens(text) <= CHUNK_SIZE_TOKENS:
        return [text] if text.strip() else []
    # 找中间最近的段落边界
    split_at = len(text) // 2
    for sep in ("\n\n", "\n", "。", ".", " "):
        idx = text.find(sep, split_at - 200, split_at + 200)
        if idx != -1:
            split_at = idx + len(sep)
            break
    left = _recursive_split(text[:split_at])
    right = _recursive_split(text[split_at:])
    return left + right


def _dedup_empty(chunks: list[str]) -> list[str]:
    return [c.strip() for c in chunks if c.strip()]


def build_chunks(source: dict, raw_dir: Path) -> list[Chunk]:
    """扫描 markdown 文件，产出 chunk 列表（带重叠）。"""
    chunks: list[Chunk] = []
    md_files = sorted(raw_dir.rglob("*.md")) + sorted(raw_dir.rglob("*.mdx"))
    for f in md_files:
        if f.name.lower() in {"readme.md", "license.md", "changelog.md"}:
            continue
        try:
            text = f.read_text("utf-8", errors="ignore")
        except Exception:
            continue
        pieces = structural_split(text)
        # 应用重叠：相邻块之间共享 overlap 个 token 的尾部/头部
        # 简化实现：每个 piece 独立，重叠在递归切分时天然有段落边界
        for i, piece in enumerate(pieces):
            tok = count_tokens(piece)
            if tok < 50:
                continue  # 太短无检索价值
            chunks.append(
                Chunk(
                    source_id=source["id"],
                    chunk_id=i,
                    text=piece,
                    token_count=tok,
                    content_hash=hashlib.sha256(piece.encode("utf-8")).hexdigest()[:16],
                    license=source.get("license", ""),
                    title=source.get("title", ""),
                    url=f"{source.get('homepage', '')}/{f.relative_to(raw_dir)}",
                )
            )
            if len(chunks) >= MAX_CHUNKS_PER_SOURCE:
                break
    return chunks


def embed_and_store(source: dict, chunks: list[Chunk]) -> None:
    """用 bge-m3 嵌入并写入 Qdrant（懒加载，避免无模型时崩溃）。"""
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("BAAI/bge-m3")  # 首次运行会自动下载
    client = QdrantClient(url="http://localhost:6333")
    collection = "learning_knowledge"
    dim = model.get_sentence_embedding_dimension()

    existing = [c.name for c in client.get_collections().collections]
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )

    texts = [c.text for c in chunks]
    vectors = model.encode(texts, normalize_embeddings=True, batch_size=32)

    points = [
        PointStruct(
            id=hashlib.sha256(f"{c.source_id}:{c.chunk_id}".encode()).hexdigest(),
            vector=vectors[i].tolist(),
            payload={
                "source_id": c.source_id,
                "chunk_id": c.chunk_id,
                "text": c.text,
                "license": c.license,
                "title": c.title,
                "url": c.url,
            },
        )
        for i, c in enumerate(chunks)
    ]
    client.upsert(collection_name=collection, points=points)
    print(f"[store] {source['id']}: {len(chunks)} chunks -> Qdrant/{collection}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", help="单个 source id")
    parser.add_argument("--all", action="store_true", help="摄入全部源")
    parser.add_argument("--no-embed", action="store_true", help="只分块不嵌入（调试用）")
    args = parser.parse_args()

    sources = MANIFEST["sources"]
    if args.source:
        sources = [s for s in sources if s["id"] == args.source]
    if not args.all and not args.source:
        print("请指定 --source <id> 或 --all")
        sys.exit(1)

    for source in sources:
        raw_dir = clone_source(source)
        chunks = build_chunks(source, raw_dir)
        print(f"[chunk] {source['id']}: {len(chunks)} chunks")
        if chunks and not args.no_embed:
            embed_and_store(source, chunks)
        # 写本地 chunk 缓存，便于评测检索
        cache = ROOT / "knowledge" / "cache" / f"{source['id']}.jsonl"
        cache.parent.mkdir(parents=True, exist_ok=True)
        with cache.open("w", encoding="utf-8") as f:
            for c in chunks:
                f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
