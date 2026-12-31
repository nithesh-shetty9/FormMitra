"""Indian language to English using AI4Bharat IndicTrans2."""
import importlib.util
import logging
import re
import threading
from pathlib import Path
from typing import Protocol

from app.core.errors import AppError, ModelNotReadyError

logger = logging.getLogger("formfiller.models.translation")

LANGUAGE_CODES = {"kn": "kan_Knda", "te": "tel_Telu", "ta": "tam_Taml", "ml": "mal_Mlym"}
BATCH_SIZE = 4


class TranslationService(Protocol):
    def ensure_ready(self) -> None: ...
    def translate(self, text: str, language: str) -> str: ...


def split_sentences(text: str) -> list[str]:
    """IndicTrans2 is a sentence level model. Split only on punctuation followed by space."""
    return [s for s in (p.strip() for p in re.split(r"(?<=[.?!।])\s+", text)) if s]


class IndicTrans2TranslationService:
    def __init__(self, model_dir: Path, device: str = "auto"):
        self.model_dir, self.device = model_dir, device
        self._bundle = None
        # IndicProcessor keeps a placeholder queue between pre and post processing,
        # so one request must finish both before the next one starts.
        self._lock = threading.Lock()

    def ensure_ready(self) -> None:
        if self._bundle is not None:
            return
        missing = [m for m in ("torch", "transformers", "IndicTransToolkit") if importlib.util.find_spec(m) is None]
        if missing:
            raise ModelNotReadyError("Translation is not installed. Run: pip install -r requirements-ml.txt")
        has_weights = any(self.model_dir.glob("*.safetensors")) or any(self.model_dir.glob("pytorch_model*.bin"))
        if not (self.model_dir / "config.json").is_file() or not has_weights:
            raise ModelNotReadyError(
                f"Translation model not found in '{self.model_dir.name}'. Run: python scripts/download_models.py"
            )

    def _load(self):
        if self._bundle is None:
            self.ensure_ready()
            import torch
            from IndicTransToolkit.processor import IndicProcessor
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            device = self.device if self.device != "auto" else ("cuda" if torch.cuda.is_available() else "cpu")
            try:
                # trust_remote_code runs Python shipped with the model. It is loaded from
                # the local directory only, pinned by scripts/download_models.py.
                options = {"trust_remote_code": True, "local_files_only": True}
                logger.info("Loading translation model from %s on %s", self.model_dir.name, device)
                tokenizer = AutoTokenizer.from_pretrained(self.model_dir, **options)
                model = AutoModelForSeq2SeqLM.from_pretrained(self.model_dir, **options).to(device).eval()
            except Exception as exc:
                logger.error("Translation model load failed: %s", type(exc).__name__)
                raise ModelNotReadyError("The translation model failed to load. See the README troubleshooting section.") from exc
            self._bundle = (torch, tokenizer, model, IndicProcessor(inference=True), device)
            logger.info("Translation model loaded")
        return self._bundle

    def translate(self, text: str, language: str) -> str:
        source = LANGUAGE_CODES[language]
        sentences = split_sentences(text)
        results: list[str] = []
        with self._lock:
            torch, tokenizer, model, processor, device = self._load()
            for start in range(0, len(sentences), BATCH_SIZE):
                batch = processor.preprocess_batch(sentences[start:start + BATCH_SIZE], src_lang=source, tgt_lang="eng_Latn")
                inputs = tokenizer(
                    batch, truncation=True, padding="longest",
                    return_tensors="pt", return_attention_mask=True,
                ).to(device)
                with torch.no_grad():
                    tokens = model.generate(**inputs, use_cache=True, min_length=0, max_length=256, num_beams=5)
                decoded = tokenizer.batch_decode(tokens, skip_special_tokens=True, clean_up_tokenization_spaces=True)
                results += processor.postprocess_batch(decoded, lang="eng_Latn")
        english = " ".join(r.strip() for r in results).strip()
        if not english:
            raise AppError(422, "empty_translation", "The speech could not be translated. Please try again.")
        return english
