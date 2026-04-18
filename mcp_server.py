from __future__ import annotations

import ast
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP


MAGIC_NUMBER_WHITELIST = {0, 1, -1}
NESTING_DEPTH_THRESHOLD = 3
FUNCTION_LENGTH_THRESHOLD = 50
_MIN_CHUNK_CHARS = 50


def _tokenize(text: str) -> list[str]:
    return re.findall(r'\b[a-z0-9]+\b', text.lower())


def _tfidf_score(
    query_tokens: list[str],
    chunk_tokens: list[str],
    idf: dict[str, float],
) -> float:
    if not chunk_tokens:
        return 0.0
    freq = Counter(chunk_tokens)
    length = len(chunk_tokens)
    return sum((freq.get(t, 0) / length) * idf.get(t, 0.0) for t in query_tokens)


mcp = FastMCP("complexity-analyzer")


class ComplexityScanner(ast.NodeVisitor):
    def __init__(self) -> None:
        self.deeply_nested_loops: list[dict[str, Any]] = []
        self.magic_numbers: list[dict[str, Any]] = []
        self.long_functions: list[dict[str, Any]] = []
        self._loop_depth = 0

    def visit_For(self, node: ast.For) -> Any:
        self._visit_loop(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> Any:
        self._visit_loop(node)

    def visit_While(self, node: ast.While) -> Any:
        self._visit_loop(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
        self._record_function_length(node)
        previous_depth = self._loop_depth
        self._loop_depth = 0
        self.generic_visit(node)
        self._loop_depth = previous_depth

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Any:
        self._record_function_length(node)
        previous_depth = self._loop_depth
        self._loop_depth = 0
        self.generic_visit(node)
        self._loop_depth = previous_depth

    def visit_ClassDef(self, node: ast.ClassDef) -> Any:
        previous_depth = self._loop_depth
        self._loop_depth = 0
        self.generic_visit(node)
        self._loop_depth = previous_depth

    def visit_Constant(self, node: ast.Constant) -> Any:
        value = node.value
        if isinstance(value, bool):
            return
        if isinstance(value, (int, float, complex)) and value not in MAGIC_NUMBER_WHITELIST:
            self.magic_numbers.append({"line": node.lineno, "value": value})

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Any:
        if isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            value = node.operand.value
            if not isinstance(value, bool) and isinstance(value, (int, float, complex)):
                literal_value = -value
                if literal_value not in MAGIC_NUMBER_WHITELIST:
                    self.magic_numbers.append({"line": node.lineno, "value": literal_value})
                return
        self.generic_visit(node)

    def _visit_loop(self, node: ast.stmt) -> None:
        self._loop_depth += 1
        if self._loop_depth >= NESTING_DEPTH_THRESHOLD:
            self.deeply_nested_loops.append(
                {
                    "line": node.lineno,
                    "kind": type(node).__name__,
                    "nesting_depth": self._loop_depth,
                }
            )
        self.generic_visit(node)
        self._loop_depth -= 1

    def _record_function_length(self, node: ast.AST) -> None:
        end_lineno = getattr(node, "end_lineno", None)
        if end_lineno is None:
            return
        length = end_lineno - node.lineno + 1
        if length > FUNCTION_LENGTH_THRESHOLD:
            self.long_functions.append(
                {
                    "name": getattr(node, "name", "<anonymous>"),
                    "line": node.lineno,
                    "end_line": end_lineno,
                    "length": length,
                }
            )


@mcp.tool()
def analyze_complexity(file_path: str) -> dict[str, Any]:
    path = Path(file_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        source = path.read_text(encoding="latin-1")

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return {
            "file_path": str(path),
            "error": str(exc),
            "counts": {"deeply_nested_loops": 0, "magic_numbers": 0, "long_functions": 0},
            "details": {"deeply_nested_loops": [], "magic_numbers": [], "long_functions": []},
            "total_junior_indicators": 0,
        }

    scanner = ComplexityScanner()
    scanner.visit(tree)

    counts = {
        "deeply_nested_loops": len(scanner.deeply_nested_loops),
        "magic_numbers": len(scanner.magic_numbers),
        "long_functions": len(scanner.long_functions),
    }

    return {
        "file_path": str(path),
        "counts": counts,
        "details": {
            "deeply_nested_loops": scanner.deeply_nested_loops,
            "magic_numbers": scanner.magic_numbers,
            "long_functions": scanner.long_functions,
        },
        "total_junior_indicators": sum(counts.values()),
    }


@mcp.tool()
def retrieve_context(query: str, top_k: int = 3) -> dict[str, Any]:
    # Retriever-Generator (RAG) pattern: rather than concatenating every knowledge
    # file into a single prompt on every call, we retrieve only the top-k chunks
    # relevant to the current query. This keeps token cost proportional to query
    # complexity rather than knowledge-base size, and lets the /knowledge directory
    # grow (more resumes, multiple JDs, notes) without hitting context-window limits.
    knowledge_dir = Path(__file__).parent / "knowledge"
    if not knowledge_dir.exists():
        return {
            "query": query,
            "results": [],
            "error": "No /knowledge directory found. Create it and add .txt or .md files (e.g. resume.md, job_description.md).",
        }

    chunks: list[dict[str, Any]] = []
    for file_path in sorted(knowledge_dir.iterdir()):
        if file_path.suffix not in {".txt", ".md"}:
            continue
        text = file_path.read_text(encoding="utf-8", errors="replace")
        for para in re.split(r'\n\s*\n', text):
            para = para.strip()
            if len(para) >= _MIN_CHUNK_CHARS:
                chunks.append({"source": file_path.name, "text": para, "tokens": _tokenize(para)})

    if not chunks:
        return {
            "query": query,
            "results": [],
            "error": "No readable content found in /knowledge directory.",
        }

    num_chunks = len(chunks)
    doc_freq: Counter[str] = Counter()
    for chunk in chunks:
        for term in set(chunk["tokens"]):
            doc_freq[term] += 1
    idf = {term: math.log(num_chunks / (freq + 1)) + 1 for term, freq in doc_freq.items()}

    query_tokens = _tokenize(query)
    scored = sorted(
        [
            {
                "source": chunk["source"],
                "chunk": chunk["text"],
                "score": round(_tfidf_score(query_tokens, chunk["tokens"], idf), 4),
            }
            for chunk in chunks
        ],
        key=lambda x: x["score"],
        reverse=True,
    )

    return {
        "query": query,
        "results": scored[:top_k],
        "total_chunks_searched": num_chunks,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")