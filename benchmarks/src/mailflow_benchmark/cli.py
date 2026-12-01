from __future__ import annotations

import argparse
import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from .catalog import Catalog
from .config import Settings
from .dataset import DatasetValidationError, load_dataset
from .synthetic_boundary import RegistryError, UnregisteredDatasetError
from .ollama import OllamaClient, OllamaError
from .report import write_reports
from .runner import run
from .runner_v2 import run_variant, _challenge
from .report_v2 import write_variant_reports
from .variants import VARIANTS, rules_hash
from .reference_eval import evaluate_challenge_references
from .comparison import compare_phase2
from .replay import replay_hybrid
from .phase3_reporting import build_phase3_report
from .payload_export import export_payloads


def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic MailFlow Ollama benchmark")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-dataset", help="Validate the synthetic fixture without network access")
    commands.add_parser("check-references", help="Evaluate candidate patterns on annotated development challenge cases offline")
    commands.add_parser("compare-phase2", help="Compare saved Phase 2 smoke reports offline")
    commands.add_parser("recalculate-baseline", help="Re-score saved smoke responses offline into a new directory")
    replay = commands.add_parser("replay-hybrid", help="Apply candidate hybrid rules to a saved development simplified run; no inference")
    replay.add_argument("--source-run", type=Path, required=True)
    replay.add_argument("--dataset-kind", choices=("original", "challenge"), required=True)
    replay.add_argument("--output-dir", type=Path, required=True)
    phase3 = commands.add_parser("phase3-report", help="Regenerate Phase 3 development comparison from saved runs; no inference")
    phase3.add_argument("--output-dir", type=Path, default=Settings().output_dir / "phase3")
    payloads = commands.add_parser("export-payloads", help="Reconstruct and verify exact saved Ollama requests; no inference")
    payloads.add_argument("--source-run", type=Path, required=True)
    payloads.add_argument("--dataset-kind", choices=("original", "challenge"), required=True)
    payloads.add_argument("--output-dir", type=Path, required=True)
    models = commands.add_parser("check-models", help="Read /api/tags only; no inference")
    models.add_argument("--endpoint", default=Settings().endpoint)
    live = commands.add_parser("run-live", help="Explicit, sequential Ollama inference")
    live.add_argument("--mode", choices=("smoke", "development", "benchmark"), required=True)
    live.add_argument("--variant", choices=VARIANTS, default="baseline")
    live.add_argument("--transport", choices=("generate", "chat"), default="generate")
    live.add_argument("--dataset-kind", choices=("original", "challenge"), default="original")
    live.add_argument("--dataset-path", type=Path)
    live.add_argument("--resume", action="store_true")
    live.add_argument("--endpoint", default=Settings().endpoint)
    live.add_argument("--models", nargs="+", default=list(Settings().models))
    live.add_argument("--context-size", type=int, default=4096)
    live.add_argument("--output-tokens", type=int, default=512)
    live.add_argument("--repeats", type=int, default=1)
    live.add_argument("--keep-alive", default="30s")
    live.add_argument("--timeout", type=float, default=120)
    live.add_argument("--retries", type=int, default=1)
    live.add_argument("--output-dir", type=Path)
    phase31 = commands.add_parser("run-phase31", help="Bounded Qwen 14B development-only candidate")
    phase31.add_argument("--dataset-kind", choices=("original", "challenge", "synthetic"), required=True)
    phase31.add_argument("--output-dir", type=Path, required=True)
    phase31.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "check-dataset":
            cases, digest = load_dataset(Settings().dataset, Catalog())
            print(f"Validated {len(cases)} synthetic provisional cases ({sum(c.split == 'development' for c in cases)} development, {sum(c.split == 'test' for c in cases)} frozen test); SHA-256 {digest}")
            challenge, challenge_hash = _challenge(Settings().dataset.parent / "development_challenge.json", Catalog())
            print(f"Validated {len(challenge)} separate development challenge cases; SHA-256 {challenge_hash}")
        elif args.command == "recalculate-baseline":
            source = Settings().output_dir / "smoke-20261127T205210Z" / "run.json"
            historical = json.loads(source.read_text(encoding="utf-8"))
            historical.update(variant="baseline", transport="generate", dataset_kind="original",
                              rule_config_hash=rules_hash(), rule_config_enabled=False, historical_baseline=True)
            target = Settings().output_dir / "baseline-corrected-historical"
            write_variant_reports(historical, target)
            print(f"Corrected historical report: {target.resolve()}")
        elif args.command == "check-references":
            result = evaluate_challenge_references(Settings().dataset.parent / "development_challenge.json")
            destination = Settings().output_dir / "challenge_reference_validation.json"
            destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(f"Reference validation: {destination.resolve()} — {result['metrics']}")
        elif args.command == "compare-phase2":
            result = compare_phase2()
            print(f"Comparison: {(Settings().output_dir / 'phase2-comparison.md').resolve()} — {result['scored_new_requests']} new scored cases")
        elif args.command == "check-models":
            with OllamaClient(args.endpoint, 5, 0) as client:
                available = client.models()
            for name in Settings().models:
                print(f"{name}: {'available ' + str(available[name]) if name in available else 'UNAVAILABLE'}")
        elif args.command == "replay-hybrid":
            source = json.loads(args.source_run.read_text(encoding="utf-8"))
            if source.get("dataset_kind") != args.dataset_kind:
                raise ValueError("Dataset kind does not match saved run")
            dataset = Settings().dataset if args.dataset_kind == "original" else Settings().dataset.parent / "development_challenge.json"
            result = replay_hybrid(source, dataset)
            write_variant_reports(result, args.output_dir)
            print(f"Offline hybrid replay: {args.output_dir.resolve()}")
        elif args.command == "phase3-report":
            build_phase3_report(args.output_dir)
            print(f"Phase 3 report: {(args.output_dir / 'PHASE3_REPORT.md').resolve()}")
        elif args.command == "export-payloads":
            source = json.loads(args.source_run.read_text(encoding="utf-8"))
            if source.get("dataset_kind") != args.dataset_kind:
                raise ValueError("Dataset kind does not match saved run")
            dataset = Settings().dataset if args.dataset_kind == "original" else Settings().dataset.parent / "development_challenge.json"
            export_payloads(source, dataset, args.output_dir)
            print(f"Verified request payloads: {args.output_dir.resolve()}")
        elif args.command == "run-phase31":
            if args.output_dir.exists() and not args.resume:
                parser.error("Output directory exists; use --resume only for an interrupted matching run")
            dataset = {
                "original": Settings().dataset,
                "challenge": Settings().dataset.parent / "development_challenge.json",
                "synthetic": Settings().dataset.parent / "phase31_synthetic.json",
            }[args.dataset_kind]
            settings = Settings(
                endpoint="http://127.0.0.1:11435", models=("qwen2.5:14b",),
                dataset=dataset, context_size=4096, output_tokens=512,
                temperature=0, seed=42, keep_alive="10s", timeout_seconds=120,
                retries=0, repeats=1,
            )
            result = run_variant(
                "development", settings, "simplified_schema", transport="chat",
                dataset_kind=args.dataset_kind, checkpoint=args.output_dir / "progress.json",
                resume=args.resume, candidate_phase31=True,
            )
            write_variant_reports(result, args.output_dir)
            export_payloads(result, dataset, args.output_dir)
            print(f"Phase 3.1 candidate: {args.output_dir.resolve()}")
        else:
            settings = Settings(endpoint=args.endpoint, models=tuple(args.models), context_size=args.context_size,
                                output_tokens=args.output_tokens, repeats=args.repeats, keep_alive=args.keep_alive,
                                timeout_seconds=args.timeout, retries=args.retries,
                                dataset=args.dataset_path or (Settings().dataset.parent / "development_challenge.json" if args.dataset_kind == "challenge" else Settings().dataset))
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            if args.resume and not args.output_dir:
                parser.error("--resume requires --output-dir")
            destination = args.output_dir or settings.output_dir / f"{args.mode}-{args.variant}-{args.transport}-{stamp}"
            result = run_variant(args.mode, settings, args.variant, transport=args.transport,
                                 dataset_kind=args.dataset_kind, checkpoint=destination / "progress.json",
                                 resume=args.resume)
            summary = write_variant_reports(result, destination)
            print(f"Reports: {destination.resolve()}")
            for model in summary["models"]:
                recall = model["end_to_end"]["p1_recall"]
                recall_text = f"{recall:.3f}" if recall is not None else "n/a"
                print(f"{model['model']}: {model['status']}; coverage {model['end_to_end']['valid_classification_count']}/{model['end_to_end']['scheduled_cases']}; end-to-end P1 recall {recall_text}; invalid P1 {model['end_to_end']['invalid_or_missing_p1_count']}")
    except OllamaError as exc:
        parser.exit(2, f"Ollama unavailable: {exc}\n")
    except (UnregisteredDatasetError, RegistryError, DatasetValidationError) as exc:
        # Phase 4.2.2: content-free refusal (digest prefix, positions and rule names only).
        parser.exit(2, f"Refused: {exc}\n")


if __name__ == "__main__":
    main()
