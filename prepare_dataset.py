import hashlib
import json
import random
import sys
from pathlib import Path


def validate_record(obj, line_no):
    if not isinstance(obj, dict) or not isinstance(obj.get("messages"), list):
        raise ValueError(f"Line {line_no}: expected object with 'messages' list")

    msgs = obj["messages"]
    if len(msgs) < 2:
        raise ValueError(f"Line {line_no}: need at least 2 messages")

    roles = {m.get("role") for m in msgs}
    if not roles.issubset({"system", "user", "assistant"}):
        raise ValueError(f"Line {line_no}: unexpected role in {roles}")

    user_text = " ".join(m.get("content", "").strip() for m in msgs if m.get("role") == "user")
    asst_text = " ".join(m.get("content", "").strip() for m in msgs if m.get("role") == "assistant")

    if len(user_text) < 5 or len(asst_text) < 20:
        raise ValueError(f"Line {line_no}: user or assistant content too short")

    return user_text, asst_text


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 prepare_dataset.py raw_data.jsonl [out_dir]")
        sys.exit(1)

    src_path = Path(sys.argv[1])
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("dataset_out")
    out_dir.mkdir(parents=True, exist_ok=True)

    seen_hashes = set()
    valid_records = []
    errors = 0

    with src_path.open("r", encoding="utf-8") as f:
        for idx, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                u_txt, a_txt = validate_record(obj, idx)
                digest = hashlib.sha256(f"{u_txt}\n---\n{a_txt}".encode("utf-8")).hexdigest()
                if digest in seen_hashes:
                    continue
                seen_hashes.add(digest)
                valid_records.append(json.dumps({"messages": obj["messages"]}, ensure_ascii=False))
            except Exception as exc:
                errors += 1
                print(f"[SKIP] {exc}")

    random.seed(42)
    random.shuffle(valid_records)

    val_count = max(1, int(len(valid_records) * 0.1)) if len(valid_records) >= 10 else 0
    val_items = valid_records[:val_count]
    train_items = valid_records[val_count:]

    (out_dir / "train.jsonl").write_text("\n".join(train_items) + ("\n" if train_items else ""), encoding="utf-8")
    (out_dir / "val.jsonl").write_text("\n".join(val_items) + ("\n" if val_items else ""), encoding="utf-8")

    print(f"Valid unique examples: {len(valid_records)} | Skipped errors: {errors}")
    print(f"Saved: {out_dir / 'train.jsonl'} ({len(train_items)}) and {out_dir / 'val.jsonl'} ({len(val_items)})")


if __name__ == "__main__":
    main()
