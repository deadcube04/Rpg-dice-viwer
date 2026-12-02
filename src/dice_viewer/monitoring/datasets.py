"""Freeze and inspect the actual train/validation inputs for final monitoring.

No inference, networking, training or modification of the scientific dataset.
Selection uses seeded SHA-256 ordering and round-robin over existing groups.
"""

import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[3]
SELECTION_VERSION = "sha256-group-round-robin-v1"
MAX_BYTES = 10_485_760
HEX_ID = re.compile(r"[0-9a-f]{24}\Z")
HEX_SHA = re.compile(r"[0-9a-f]{64}\Z")
SPLITS = {"reference": "train", "production": "val"}
KINDS = {"d4", "d6", "d8", "d10", "d10_tens", "d12", "d20"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path.name}")
    return value


def write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def within(base: Path, name: str) -> Path:
    relative = Path(name)
    if relative.is_absolute() or relative.drive or ".." in relative.parts:
        raise ValueError("Expected a relative path without traversal")
    result = (base / relative).resolve()
    if not result.is_relative_to(base.resolve()):
        raise ValueError("Path leaves the intended directory")
    return result


def load_config(path: Path) -> dict:
    config = read_json(path)
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported monitoring config version")
    if config.get("selection_version") != SELECTION_VERSION:
        raise ValueError("Unsupported selection recipe")
    if type(config.get("seed")) is not int or config.get("images_per_dataset") != 100:
        raise ValueError("This protocol requires an integer seed and 100+100 images")
    if config.get("transformations") != []:
        raise ValueError("The approved design preserves training/validation bytes")
    if set(config.get("source_files", {})) != {
        "train_split", "val_split", "training_run", "training_view",
        "training_dataset_config", "release", "release_pointer", "dataset_approval",
    }:
        raise ValueError("Missing or unexpected provenance sources")
    return config


def check_sources(config: dict) -> dict[str, Path]:
    paths = {}
    for name, entry in config["source_files"].items():
        source = within(ROOT, entry["path"])
        if sha256(source) != entry["sha256"]:
            raise ValueError(f"Provenance changed: {name}")
        paths[name] = source
    run = read_json(paths["training_run"])
    release = read_json(paths["release"])
    pointer = read_json(paths["release_pointer"])
    approval = read_json(paths["dataset_approval"])
    if (run.get("run_id") != config["training_run_id"]
            or run.get("dataset_version") != config["dataset_version"]
            or release.get("candidate_id") != run["run_id"]
            or release.get("release_id") != config["release_id"]
            or pointer.get("release_id") != config["release_id"]
            or not release.get("model_approved")
            or not release.get("integrated_flow_approved")
            or not approval.get("approved")):
        raise ValueError("Training, dataset approval and release are inconsistent")
    if approval.get("checksum_index_sha256") != run.get("dataset_checksum_index"):
        raise ValueError("Training and approved dataset checksums disagree")
    view = read_json(paths["training_view"])
    if view.get("e2_included") is not False:
        raise ValueError("The training view must exclude E2")
    # The run-local YAML contains an original absolute path; do not reuse it.
    # These two declarations establish the folders actually consumed in the run.
    declarations = {
        line.strip() for line in paths["training_dataset_config"].read_text().splitlines()
    }
    if not {"train: images/train", "val: images/val"}.issubset(declarations):
        raise ValueError("Unexpected detector training/validation layout")
    return paths


def split_rows(path: Path, split: str) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                raise ValueError("Blank line in scientific split manifest")
            row = json.loads(line)
            if (row.get("split") != split or row.get("role") != "e1"
                    or not isinstance(row.get("group_id"), str)
                    or not HEX_ID.fullmatch(row.get("image_id", ""))
                    or not HEX_SHA.fullmatch(row.get("prepared_image_sha256", ""))
                    or not HEX_SHA.fullmatch(row.get("pixel_sha256", ""))):
                raise ValueError(f"Invalid {split} provenance record")
            rows.append(row)
    ids = [row["image_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError(f"Repeated image_id in {split}")
    return rows


def rank(seed: int, split: str, kind: str, identifier: str) -> str:
    return hashlib.sha256(
        f"{SELECTION_VERSION}|{seed}|{split}|{kind}|{identifier}".encode("utf-8")
    ).hexdigest()


def select(rows: list[dict], count: int, seed: int, split: str) -> list[dict]:
    buckets = defaultdict(list)
    for row in rows:
        buckets[row["group_id"]].append(row)
    order = sorted(buckets, key=lambda group: (rank(seed, split, "group", group), group))
    pending = {
        group: deque(sorted(buckets[group], key=lambda row: (
            rank(seed, split, "image", row["image_id"]), row["image_id"]
        ))) for group in order
    }
    selected, byte_hashes, pixel_hashes = [], set(), set()
    while len(selected) < count:
        advanced = False
        for group in order:
            queue = pending[group]
            while queue:
                row = queue.popleft()
                if (row["prepared_image_sha256"] in byte_hashes
                        or row["pixel_sha256"] in pixel_hashes):
                    continue
                selected.append(row)
                byte_hashes.add(row["prepared_image_sha256"])
                pixel_hashes.add(row["pixel_sha256"])
                advanced = True
                break
            if len(selected) == count:
                break
        if not advanced:
            raise ValueError(f"Not enough distinct images in {split}")
    return selected


def sets_disjoint(left: list[dict], right: list[dict]) -> dict[str, int]:
    intersections = {
        field: len({row[field] for row in left} & {row[field] for row in right})
        for field in ("image_id", "group_id", "prepared_image_sha256", "pixel_sha256")
    }
    if any(intersections.values()):
        raise ValueError(f"Training/validation overlap: {intersections}")
    return intersections


def inspect_image(path: Path) -> dict:
    from PIL import Image

    size = path.stat().st_size
    if not 0 < size <= MAX_BYTES:
        raise ValueError(f"Invalid API input byte size: {path.name}")
    with Image.open(path) as image:
        if image.format != "PNG" or image.mode != "RGB":
            raise ValueError(f"Expected the prepared static RGB PNG: {path.name}")
        width, height = image.size
        if (max(width, height) > 4096 or width * height > 16_000_000
                or getattr(image, "n_frames", 1) != 1):
            raise ValueError(f"Image outside the API contract: {path.name}")
        image.verify()
    with Image.open(path) as image:
        image.load()
    return {"width": width, "height": height, "bytes": size, "content_type": "image/png"}


def source_for(config: dict, row: dict, split: str) -> tuple[Path, Path]:
    expected = f"yolo/images/{split}/{row['image_id']}.png"
    if row["prepared_image"] != expected:
        raise ValueError("Unexpected prepared scene location")
    dataset = within(ROOT, config["dataset_root"])
    view = within(ROOT, config["training_view_root"])
    return within(dataset, expected), within(view, f"images/{split}/{row['image_id']}.png")


def build_record(config: dict, row: dict, dataset_id: str, sequence: int) -> dict:
    split = SPLITS[dataset_id]
    source, trained_source = source_for(config, row, split)
    expected = row["prepared_image_sha256"]
    if sha256(source) != expected or sha256(trained_source) != expected:
        raise ValueError(f"Input differs from prepared/trained bytes: {row['image_id']}")
    info = inspect_image(source)
    if info["width"] != row["width"] or info["height"] != row["height"]:
        raise ValueError("Prepared image dimensions differ from the manifest")
    types = Counter()
    for instance in row["instances"]:
        label = instance.get("die_type") or "unknown"
        if label not in KINDS | {"unknown"}:
            raise ValueError("Unexpected annotation type")
        types[label] += 1
    return {
        "sequence": sequence,
        "input_id": row["image_id"],
        "dataset_id": dataset_id,
        "split": split,
        "group_id": row["group_id"],
        "source": row["source"],
        "source_image": row["path"],
        "source_sha256": row["sha256"],
        "source_pixel_sha256": row["pixel_sha256"],
        "archive_sha256": row["archive_sha256"],
        "image": f"inputs/{dataset_id}/{row['image_id']}.png",
        "prepared_image": row["prepared_image"],
        "training_view_image": f"images/{split}/{row['image_id']}.png",
        "sha256": row["prepared_image_sha256"],
        "training_view_sha256": row["prepared_image_sha256"],
        "same_bytes_as_training_view": True,
        "transformations": [],
        "annotated_types": dict(sorted(types.items())),
        "annotated_instances": len(row["instances"]),
        **info,
    }


def manifest(config: dict, dataset_id: str, records: list[dict]) -> dict:
    return {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "source_split": SPLITS[dataset_id],
        "dataset_version": config["dataset_version"],
        "training_run_id": config["training_run_id"],
        "release_id": config["release_id"],
        "seed": config["seed"],
        "selection_version": SELECTION_VERSION,
        "image_count": len(records),
        "records": records,
    }


def summarize(rows: list[dict], pool: list[dict]) -> dict:
    groups = Counter(row["group_id"] for row in rows)
    types = Counter()
    for row in rows:
        types.update(row["annotated_types"])
    return {
        "images": len(rows),
        "pool_images": len(pool),
        "groups": len(groups),
        "pool_groups": len({row["group_id"] for row in pool}),
        "unique_byte_hashes": len({row["sha256"] for row in rows}),
        "unique_source_pixel_hashes": len({row["source_pixel_sha256"] for row in rows}),
        "same_bytes_as_training_view": sum(row["same_bytes_as_training_view"] for row in rows),
        "groups_counts": dict(sorted(groups.items())),
        "source_counts": dict(sorted(Counter(row["source"] for row in rows).items())),
        "annotated_type_counts": dict(sorted(types.items())),
        "annotated_instance_count_distribution": dict(sorted(Counter(
            str(row["annotated_instances"]) for row in rows
        ).items())),
        "width_range": [min(row["width"] for row in rows), max(row["width"] for row in rows)],
        "height_range": [min(row["height"] for row in rows), max(row["height"] for row in rows)],
        "total_bytes": sum(row["bytes"] for row in rows),
    }


def review_artifacts(output: Path, manifests: dict) -> None:
    from PIL import Image, ImageDraw

    review = output / "review"
    review.mkdir()
    sections = []
    for dataset_id, document in manifests.items():
        cards = []
        records = document["records"]
        for start in (0, 50):
            sheet = Image.new("RGB", (1500, 1110), "#ededeb")
            draw = ImageDraw.Draw(sheet)
            draw.text((16, 12), f"{dataset_id} | {document['source_split']} | {start+1}-{start+50}", fill="#171717")
            for offset, row in enumerate(records[start:start + 50]):
                col, line = offset % 10, offset // 10
                x, y = col * 150, 50 + line * 210
                with Image.open(output / row["image"]) as image:
                    thumbnail = image.copy()
                thumbnail.thumbnail((142, 154))
                sheet.paste(thumbnail, (x + (150 - thumbnail.width) // 2, y))
                label = ",".join(row["annotated_types"])
                draw.text((x + 4, y + 158), f"{row['sequence']:03d} {label}", fill="#171717")
                draw.text((x + 4, y + 174), row["input_id"][:16], fill="#484848")
                draw.text((x + 4, y + 190), f"{row['width']}x{row['height']}", fill="#484848")
                small = review / f"{dataset_id}-{row['sequence']:03d}.jpg"
                thumbnail.save(small, quality=85)
                image_url = html.escape(row["image"], quote=True)
                cards.append(
                    f'<figure><a href="{image_url}" target="_blank">'
                    f'<img loading="lazy" src="review/{small.name}" alt="Imagem {row["sequence"]}"></a>'
                    f'<figcaption>{row["sequence"]:03d} · {html.escape(label)}<br>'
                    f'<code>{row["input_id"]}</code><br>{row["width"]}×{row["height"]}</figcaption></figure>'
                )
            sheet.save(review / f"{dataset_id}-{start+1:03d}-{start+50:03d}.jpg", quality=92)
        sections.append(
            f'<section id="{dataset_id}"><h2>{dataset_id} · {document["source_split"]} · 100 imagens</h2>'
            '<div class="grid">' + "".join(cards) + "</div></section>"
        )
    page = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Etapa 1 — revisão dos conjuntos MLOps</title>
<style>body{margin:24px;font:16px system-ui;background:#fafaf8;color:#222;max-width:1600px}
a{color:#164d70}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
figure{margin:0;border:1px solid #ccc;padding:12px}img{width:100%;height:170px;object-fit:contain}
figcaption{font-size:13px;line-height:1.7}code{overflow-wrap:anywhere}section{margin-top:36px}</style>
<h1>Revisão manual — etapa 1</h1>
<p>100 imagens efetivamente usadas no treino e 100 na validação. Clique para abrir os bytes completos.</p>
<p>A miniatura é apenas uma prévia; o input preserva os bytes preparados da execução original.
Os tipos exibidos vêm das anotações, não de uma inferência nova.</p>
<p><a href="#reference">Treino / referência</a> · <a href="#production">Validação / produção simulada</a></p>
<p>Confira legibilidade, dados físicos de RPG, enquadramentos e plausibilidade de uso.
Esta galeria não envia requisições e não aprova automaticamente os conjuntos.</p>
'''
    (output / "review.html").write_text(page + "".join(sections) + "</html>\n", encoding="utf-8", newline="\n")


def prepare(config_path: Path, output: Path) -> dict:
    config = load_config(config_path)
    sources = check_sources(config)
    if output.exists():
        raise ValueError("Output already exists; use verify or choose a new directory")
    if not output.resolve().is_relative_to((ROOT / "data/monitoring").resolve()):
        raise ValueError("Preparation output must be inside data/monitoring")
    pools = {key: split_rows(sources[f"{split}_split"], split) for key, split in SPLITS.items()}
    view = read_json(sources["training_view"])
    for key, split in SPLITS.items():
        if len(pools[key]) != view["images"][split]:
            raise ValueError("Split size differs from the recorded training view")
    pool_overlap = sets_disjoint(pools["reference"], pools["production"])
    chosen = {key: select(pool, 100, config["seed"], SPLITS[key]) for key, pool in pools.items()}
    selected_overlap = sets_disjoint(chosen["reference"], chosen["production"])
    manifests = {
        key: manifest(config, key, [build_record(config, row, key, index + 1)
                                  for index, row in enumerate(rows)])
        for key, rows in chosen.items()
    }
    # Validate every selected input before creating the new output directory.
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "protocol.json", config)
    for key, document in manifests.items():
        (output / "inputs" / key).mkdir(parents=True)
        for row, selected in zip(document["records"], chosen[key]):
            source, _ = source_for(config, selected, SPLITS[key])
            destination = output / row["image"]
            with destination.open("xb") as stream:
                stream.write(source.read_bytes())
            if sha256(destination) != row["sha256"]:
                raise ValueError("Copied bytes changed during materialization")
        write_json(output / f"{key}.json", document)
        write_json(output / f"{key}-load.json", {"images": [row["image"] for row in document["records"]]})
    review_artifacts(output, manifests)
    summary = {
        "schema_version": 1,
        "stage": 1,
        "status": "prepared_awaiting_manual_validation",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "human_validation": "pending",
        "next_stage_authorized": False,
        "inference_requests_sent": 0,
        "seed": config["seed"],
        "selection_version": SELECTION_VERSION,
        "release_id": config["release_id"],
        "training_run_id": config["training_run_id"],
        "dataset_version": config["dataset_version"],
        "pool_intersections": pool_overlap,
        "selected_intersections": selected_overlap,
        "e2_inputs_read_or_selected": False,
        "datasets": {key: summarize(doc["records"], pools[key]) for key, doc in manifests.items()},
        "limitations": config["limitations"],
    }
    write_json(output / "summary.json", summary)
    hashes = {
        file.relative_to(output).as_posix(): sha256(file)
        for file in sorted(output.rglob("*")) if file.is_file()
    }
    write_json(output / "freeze.json", {
        "schema_version": 1,
        "files": hashes,
        "source_files": config["source_files"],
        "implementation_files": {
            name: sha256(ROOT / name) for name in (
                "tools/monitoring.py", "src/dice_viewer/monitoring/__init__.py",
                "src/dice_viewer/monitoring/datasets.py",
            )
        },
        "note": "Integrity snapshot, not a signature or human approval. freeze.json excludes itself.",
    })
    return verify(output)


def verify(output: Path) -> dict:
    freeze = read_json(output / "freeze.json")
    if freeze.get("schema_version") != 1:
        raise ValueError("Unsupported freeze version")
    expected_files = freeze["files"]
    actual_files = {file.relative_to(output).as_posix() for file in output.rglob("*") if file.is_file()}
    if actual_files != set(expected_files) | {"freeze.json"}:
        raise ValueError("Package contains missing or unexpected files")
    for name, expected in expected_files.items():
        if sha256(within(output, name)) != expected:
            raise ValueError(f"Frozen file changed: {name}")
    config = load_config(output / "protocol.json")
    check_sources(config)
    if freeze["source_files"] != config["source_files"]:
        raise ValueError("Frozen provenance and protocol differ")
    implementation_current = all(
        sha256(within(ROOT, name)) == expected
        for name, expected in freeze["implementation_files"].items()
    )
    documents = {key: read_json(output / f"{key}.json") for key in SPLITS}
    all_rows = {}
    for key, split in SPLITS.items():
        pool = split_rows(within(ROOT, config["source_files"][f"{split}_split"]["path"]), split)
        expected_rows = select(pool, 100, config["seed"], split)
        canonical = [build_record(config, row, key, index + 1) for index, row in enumerate(expected_rows)]
        if documents[key] != manifest(config, key, canonical):
            raise ValueError(f"Frozen selection is not reproducible: {key}")
        if read_json(output / f"{key}-load.json") != {"images": [row["image"] for row in canonical]}:
            raise ValueError("Load manifest and rich manifest differ")
        for row in canonical:
            if sha256(within(output, row["image"])) != row["sha256"]:
                raise ValueError("Materialized image hash differs")
        all_rows[key] = expected_rows
    intersections = sets_disjoint(all_rows["reference"], all_rows["production"])
    summary = read_json(output / "summary.json")
    if (summary["human_validation"] != "pending" or summary["next_stage_authorized"] is not False
            or summary["inference_requests_sent"] != 0):
        raise ValueError("Stage-1 snapshot must not claim approval or inference")
    return {
        "status": "ok",
        "frozen_files_verified": len(expected_files),
        "reference_images": len(all_rows["reference"]),
        "production_images": len(all_rows["production"]),
        "selected_intersections": intersections,
        "all_inputs_match_scientific_manifest_and_run_view": True,
        "deterministic_selection_reproduced": True,
        "implementation_matches_freeze": implementation_current,
        "freeze_sha256": sha256(output / "freeze.json"),
        "human_validation": "pending",
        "inference_requests_sent": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    preparation = commands.add_parser("prepare", help="Freeze 100 train and 100 validation inputs")
    preparation.add_argument("--config", type=Path, default=ROOT / "config/monitoring-final.json")
    preparation.add_argument("--output", type=Path)
    verification = commands.add_parser("verify", help="Read-only integrity and provenance verification")
    verification.add_argument("--directory", type=Path, default=ROOT / "data/monitoring/final-v1")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            config = load_config(args.config)
            output = args.output or within(ROOT, config["output"])
            result = prepare(args.config, output.resolve())
        else:
            result = verify(args.directory.resolve())
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Monitoring preparation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
