"""Download both models into MODELS_DIR.

IndicTrans2 is gated: sign in to huggingface.co, accept the terms on
https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M and set HF_TOKEN.
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1]
MODELS = {
    "whisper": ("Systran/faster-whisper-large-v3", "WHISPER_MODEL_DIR", "faster-whisper-large-v3"),
    "translation": ("ai4bharat/indictrans2-indic-en-dist-200M", "TRANSLATION_MODEL_DIR", "indictrans2-indic-en-dist-200M"),
}


def main() -> int:
    load_dotenv(BACKEND / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=MODELS)
    parser.add_argument("--translation-revision", help="Commit hash to pin the reviewed model code")
    parser.add_argument("--whisper-repo", help="e.g. Systran/faster-whisper-medium (set WHISPER_MODEL_DIR to match)")
    args = parser.parse_args()

    from huggingface_hub import snapshot_download

    root = Path(os.getenv("MODELS_DIR") or "models_store")
    root = root if root.is_absolute() else BACKEND / root
    for key, (repo, env_name, default) in MODELS.items():
        if args.only and key != args.only:
            continue
        if key == "whisper" and args.whisper_repo:
            repo = args.whisper_repo
        target = root / (os.getenv(env_name) or default)
        print(f"Downloading {repo} -> {target}")
        try:
            snapshot_download(
                repo, local_dir=target, token=os.getenv("HF_TOKEN") or None,
                revision=args.translation_revision if key == "translation" else None,
            )
        except Exception as exc:
            print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
