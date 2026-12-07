"""Compare local Whisper checkpoints on a recorded clip without starting Voice."""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "models"
DEFAULT_HF = MODELS / "whisper-small-tunisian-arabic-hf"
DEFAULT_CT2 = MODELS / "whisper-small-tunisian-arabic-ct2"
SAMPLE_RATE = 16_000
LANGUAGE = "ar"


def transcribe_transformers(audio, directory: Path, threads: int, beam: int) -> dict:
    import torch
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    if not (directory / "model.safetensors").is_file():
        raise FileNotFoundError(f"Poids Safetensors introuvables dans {directory}")

    torch.set_num_threads(threads)
    started = perf_counter()
    processor = WhisperProcessor.from_pretrained(directory, local_files_only=True)
    model = WhisperForConditionalGeneration.from_pretrained(
        directory, local_files_only=True, use_safetensors=True,
    ).eval()
    loaded = perf_counter()

    long_audio = len(audio) > 30 * SAMPLE_RATE
    inputs = processor(
        audio,
        sampling_rate=SAMPLE_RATE,
        return_tensors="pt",
        return_attention_mask=True,
        truncation=not long_audio,
        padding="longest" if long_audio else "max_length",
    )
    with torch.inference_mode():
        output = model.generate(
            input_features=inputs.input_features,
            attention_mask=inputs.attention_mask,
            language=LANGUAGE,
            task="transcribe",
            num_beams=beam,
            return_timestamps=long_audio,
        )
    text = processor.batch_decode(output, skip_special_tokens=True)[0].strip()
    return measurement("transformers-cpu", directory, text, started, loaded)


def transcribe_faster_whisper(audio, directory: Path, threads: int, beam: int) -> dict:
    from faster_whisper import WhisperModel

    if not (directory / "model.bin").is_file():
        raise FileNotFoundError(f"Modèle CTranslate2 introuvable dans {directory}")

    started = perf_counter()
    model = WhisperModel(
        str(directory), device="cpu", compute_type="int8",
        cpu_threads=threads, local_files_only=True,
    )
    loaded = perf_counter()
    segments, _ = model.transcribe(
        audio, language=LANGUAGE, task="transcribe", beam_size=beam, vad_filter=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return measurement("faster-whisper-cpu-int8", directory, text, started, loaded)


def measurement(engine, directory, text, started, loaded) -> dict:
    return {
        "engine": engine,
        "model": directory.name,
        "language": LANGUAGE,
        "text": text,
        "load_seconds": round(loaded - started, 3),
        "inference_seconds": round(perf_counter() - loaded, 3),
    }


def word_tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())


def error_rate(reference, hypothesis) -> float | None:
    if not reference:
        return None
    row = list(range(len(hypothesis) + 1))
    for i, expected in enumerate(reference, 1):
        next_row = [i]
        for j, actual in enumerate(hypothesis, 1):
            next_row.append(
                min(row[j] + 1, next_row[-1] + 1, row[j - 1] + (actual != expected))
            )
        row = next_row
    return round(row[-1] / len(reference), 4)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="Fichier audio local, par exemple WAV, M4A ou WebM")
    parser.add_argument("--reference", type=Path, help="Texte UTF-8 de la phrase réellement prononcée")
    parser.add_argument("--compare", action="store_true", help="Comparer aussi Tiny et Small multilingues")
    parser.add_argument("--with-converted", action="store_true", help="Inclure le modèle tunisien converti")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--beam-size", type=int, default=5)
    args = parser.parse_args()
    if min(args.threads, args.beam_size) < 1:
        parser.error("--threads et --beam-size doivent être positifs.")
    if not args.audio.is_file():
        parser.error(f"Fichier audio introuvable : {args.audio}")
    if args.reference and not args.reference.is_file():
        parser.error(f"Référence introuvable : {args.reference}")

    from faster_whisper.audio import decode_audio

    started = perf_counter()
    audio = decode_audio(str(args.audio), sampling_rate=SAMPLE_RATE)
    decode_seconds = round(perf_counter() - started, 3)
    if not len(audio):
        parser.error("L’enregistrement ne contient aucun échantillon audio.")
    reference = word_tokens(args.reference.read_text(encoding="utf-8-sig")) if args.reference else None

    runs = [(transcribe_transformers, DEFAULT_HF)]
    if args.compare:
        runs.extend((transcribe_faster_whisper, MODELS / name) for name in (
            "faster-whisper-tiny", "faster-whisper-small",
        ))
    if args.with_converted:
        runs.append((transcribe_faster_whisper, DEFAULT_CT2))
    for runner, directory in runs:
        result = runner(audio, directory, args.threads, args.beam_size)
        result["audio_seconds"] = round(len(audio) / SAMPLE_RATE, 3)
        result["decode_seconds"] = decode_seconds
        if reference is not None:
            hypothesis = word_tokens(result["text"])
            result["wer"] = error_rate(reference, hypothesis)
            result["cer"] = error_rate("".join(reference), "".join(hypothesis))
        print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
