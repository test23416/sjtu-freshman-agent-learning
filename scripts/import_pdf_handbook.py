from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.pdf_importer import import_all_pdfs, import_one_pdf


def main() -> None:
    args = parse_args()

    if args.all:
        stats = import_all_pdfs(
            raw_dir=args.raw_dir,
            knowledge_dir=args.knowledge_dir,
            title=args.title,
            chunk_pages=args.chunk_pages,
            min_chars=args.min_chars,
            overwrite=args.overwrite,
        )
        print(
            "Batch import finished. "
            f"Success: {stats['success']}, Skipped: {stats['skipped']}, Failed: {stats['failed']}"
        )
        return

    if args.pdf is None:
        raise SystemExit("PDF path is required unless you use --all.")

    import_one_pdf(
        pdf_path=args.pdf,
        output_path=args.output,
        title=args.title,
        chunk_pages=args.chunk_pages,
        min_chars=args.min_chars,
        overwrite=args.overwrite,
    )
    print(f"Imported {args.pdf} into {args.output}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import PDF files into the Markdown knowledge base."
    )
    parser.add_argument("pdf", type=Path, nargs="?", help="Path to one PDF file.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/knowledge/imported_handbook.md"),
        help="Output Markdown file for single PDF mode.",
    )
    parser.add_argument("--title", default="新生手册", help="Knowledge base title prefix.")
    parser.add_argument("--chunk-pages", type=int, default=3)
    parser.add_argument("--min-chars", type=int, default=80)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--knowledge-dir", type=Path, default=Path("data/knowledge"))
    return parser.parse_args()


if __name__ == "__main__":
    try:
        main()
    except (FileExistsError, RuntimeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    except KeyboardInterrupt:
        sys.exit(130)
