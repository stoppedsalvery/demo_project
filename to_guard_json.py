from __future__ import annotations

import json
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
INSTRUCT = (
    "Below is a source passage and a statement generated from it.\n"
    "Return every part of the statement that the source does not support.\n\n"
)
TAIL = (
    "\n\nReply with only JSON in this form and nothing else:\n"
    '{"unsupported": ["exact text of each unsupported span"]}\n'
    "If every part of the statement is supported, reply {\"unsupported\": []}."
)


def make_prompt(source: str, statement: str, question: str | None) -> str:
    source = (source or "").strip()
    statement = (statement or "").strip()
    question = (question or "").strip()
    body = f"Source:\n{source}\n\n"
    if question:
        body += f"Question: {question}\n\n"
    body += f"Statement:\n{statement}"
    return INSTRUCT + body + TAIL


def task(
    ref: str,
    source: str,
    statement: str,
    question: str,
    gold_spans: list[str],
    origin: str,
    task_type: str,
    partition: str,
) -> dict:
    return {
        "ref": ref,
        "gold": json.dumps({"unsupported": gold_spans}, ensure_ascii=False),
        "inputs": {"origin": origin, "task_type": task_type},
        "prompt": make_prompt(source, statement, question),
        "partition": partition,
        "max_output_tokens": 512,
    }


def pretty_bytes(n: int) -> str:
    mb = n / (1024 * 1024)
    if mb >= 10:
        return f"{round(mb)}MB"
    if mb >= 1:
        return f"{mb:.1f}MB"
    return f"{round(n / 1024)}KB"


def write_bundle(stem: str, track_source: str, tasks: list[dict]) -> Path:
    pos = sum(1 for item in tasks if item["gold"] != '{"unsupported": []}')
    payload = {
        "track": "guard",
        "source": track_source,
        "format": "microtensor-guard-json",
        "counts": {
            "tasks": len(tasks),
            "with_unsupported": pos,
            "supported": len(tasks) - pos,
        },
        "tasks": tasks,
    }
    tmp = ROOT / f"{stem}.tmp.json"
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    size = tmp.stat().st_size
    final = ROOT / f"{stem}-{len(tasks)}examples-dataset{pretty_bytes(size)}.json"
    if final.exists():
        final.unlink()
    tmp.rename(final)
    print(f"WROTE {final.name} tasks={len(tasks)} pos={pos} bytes={size}", flush=True)
    return final


def convert_halueval_qa() -> None:
    path = next(
        (
            ROOT / "pminervini-HaluEval-64507examples-dataset109MB-download69MB"
        ).glob("*qa-10000examples-dataset5.2MB*.parquet")
    )
    table = pq.read_table(path)
    tasks: list[dict] = []
    for i in range(table.num_rows):
        knowledge = table.column("knowledge")[i].as_py() or ""
        question = table.column("question")[i].as_py() or ""
        right = (table.column("right_answer")[i].as_py() or "").strip()
        hallu = (table.column("hallucinated_answer")[i].as_py() or "").strip()
        if not str(knowledge).strip() or (not right and not hallu):
            continue
        if right:
            tasks.append(
                task(
                    f"halueval-qa-{i:05d}-supported",
                    knowledge,
                    right,
                    question,
                    [],
                    "halueval",
                    "QA",
                    "train",
                )
            )
        if hallu and hallu != right:
            tasks.append(
                task(
                    f"halueval-qa-{i:05d}-hallucinated",
                    knowledge,
                    hallu,
                    question,
                    [hallu],
                    "halueval",
                    "QA",
                    "train",
                )
            )
    print(f"halu rows={table.num_rows} tasks={len(tasks)}", flush=True)
    write_bundle("pminervini-HaluEval-qa-guardjson", "pminervini/HaluEval qa", tasks)


def convert_ragtruth() -> None:
    rag_dir = ROOT / "wandb-RAGTruth-processed-17790examples-dataset124MB-download25MB"
    globs = {
        "train": "*train-15090examples*.parquet",
        "test": "*test-2700examples*.parquet",
    }
    for split, pattern in globs.items():
        path = next(rag_dir.glob(pattern))
        table = pq.read_table(path)
        tasks: list[dict] = []
        missing = 0
        for i in range(table.num_rows):
            context = table.column("context")[i].as_py() or ""
            query = table.column("query")[i].as_py() or ""
            output = (table.column("output")[i].as_py() or "").strip()
            raw_id = table.column("id")[i].as_py()
            task_type = table.column("task_type")[i].as_py() or "unknown"
            raw_labels = table.column("hallucination_labels")[i].as_py() or "[]"
            if isinstance(raw_labels, str):
                try:
                    labels = json.loads(raw_labels)
                except ValueError:
                    labels = []
            else:
                labels = raw_labels or []
            spans: list[str] = []
            seen: set[str] = set()
            for lab in labels:
                if not isinstance(lab, dict):
                    continue
                text = (lab.get("text") or "").strip()
                if not text or text in seen:
                    continue
                seen.add(text)
                if text not in output:
                    missing += 1
                spans.append(text)
            if not output:
                continue
            tasks.append(
                task(
                    f"ragtruth-{split}-{raw_id}",
                    context,
                    output,
                    query,
                    spans,
                    "ragtruth",
                    str(task_type),
                    split,
                )
            )
        print(
            f"rag {split} tasks={len(tasks)} spans_not_in_output={missing}",
            flush=True,
        )
        write_bundle(
            f"wandb-RAGTruth-processed-{split}-guardjson",
            f"wandb/RAGTruth-processed {split}",
            tasks,
        )


if __name__ == "__main__":
    convert_halueval_qa()
    convert_ragtruth()
