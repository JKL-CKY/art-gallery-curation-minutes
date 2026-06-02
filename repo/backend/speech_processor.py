import os
import tempfile
import logging
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from pathlib import Path

from .config import settings

logger = logging.getLogger(__name__)


class SpeechProcessor:
    def __init__(self):
        self.pyannote_pipeline = None
        self.whisper_model = None
        self._initialized = False

    def _initialize(self):
        if self._initialized:
            return

        try:
            import torch
            from pyannote.audio import Pipeline
            import whisper

            if settings.hf_token:
                self.pyannote_pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=settings.hf_token
                )

            self.whisper_model = whisper.load_model("base")
            self._initialized = True
        except Exception as e:
            logger.warning(f"Failed to initialize speech models: {e}")
            logger.warning("Using mock mode for speech processing")

    def diarize_audio(self, audio_path: str) -> List[Dict[str, Any]]:
        self._initialize()

        if not self.pyannote_pipeline:
            return self._mock_diarization()

        try:
            diarization = self.pyannote_pipeline(audio_path)
            segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    "start": turn.start,
                    "end": turn.end,
                    "speaker": speaker
                })
            return segments
        except Exception as e:
            logger.error(f"Diarization error: {e}")
            return self._mock_diarization()

    def transcribe_audio(self, audio_path: str) -> List[Dict[str, Any]]:
        self._initialize()

        if not self.whisper_model:
            return self._mock_transcription()

        try:
            result = self.whisper_model.transcribe(audio_path)
            segments = []
            for seg in result["segments"]:
                segments.append({
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"]
                })
            return segments
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return self._mock_transcription()

    def merge_diarization_and_transcription(
        self,
        diarization_segments: List[Dict[str, Any]],
        transcription_segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        merged = []
        for trans_seg in transcription_segments:
            speaker = self._find_speaker(trans_seg["start"], diarization_segments)
            artwork_mentions = self._extract_artwork_mentions(trans_seg["text"])
            merged.append({
                "start": trans_seg["start"],
                "end": trans_seg["end"],
                "speaker": speaker,
                "text": trans_seg["text"],
                "artwork_mentions": artwork_mentions
            })
        return merged

    def _find_speaker(self, timestamp: float, diarization_segments: List[Dict[str, Any]]) -> str:
        for seg in diarization_segments:
            if seg["start"] <= timestamp <= seg["end"]:
                return seg["speaker"]
        return "UNKNOWN"

    def _extract_artwork_mentions(self, text: str) -> List[str]:
        artwork_keywords = [
            "星月夜", "蒙娜丽莎", "向日葵", "呐喊", "睡莲",
            "星空", "记忆的永恒", "格尔尼卡", "戴珍珠耳环的少女",
            "Starry Night", "Mona Lisa", "Sunflowers", "The Scream",
            "Water Lilies", "The Persistence of Memory", "Guernica"
        ]
        mentions = []
        for keyword in artwork_keywords:
            if keyword.lower() in text.lower():
                mentions.append(keyword)
        return mentions

    def _mock_diarization(self) -> List[Dict[str, Any]]:
        return [
            {"start": 0.0, "end": 15.0, "speaker": "SPEAKER_00"},
            {"start": 15.0, "end": 30.0, "speaker": "SPEAKER_01"},
            {"start": 30.0, "end": 45.0, "speaker": "SPEAKER_02"},
            {"start": 45.0, "end": 60.0, "speaker": "SPEAKER_00"},
            {"start": 60.0, "end": 75.0, "speaker": "SPEAKER_01"},
        ]

    def _mock_transcription(self) -> List[Dict[str, Any]]:
        return [
            {
                "start": 0.0,
                "end": 15.0,
                "text": "我建议将《星月夜》放在主展厅的中央墙面上，这样观众一进门就能看到。"
            },
            {
                "start": 15.0,
                "end": 30.0,
                "text": "作为艺术家，我认为《向日葵》应该和《星月夜》形成对话，放在对面的墙面上会更好。"
            },
            {
                "start": 30.0,
                "end": 45.0,
                "text": "从灯光角度考虑，《星月夜》需要较冷的色温，大约4000K，而《向日葵》需要暖色调，3000K左右。"
            },
            {
                "start": 45.0,
                "end": 60.0,
                "text": "好的，那我们就按这个方案来。另外《睡莲》系列我建议放在侧廊，营造沉浸式的体验。"
            },
            {
                "start": 60.0,
                "end": 75.0,
                "text": "我同意，侧廊的灯光可以调暗一些，2700K的色温，配合《睡莲》的朦胧感。"
            }
        ]

    def process_audio_file(self, audio_path: str) -> List[Dict[str, Any]]:
        diarization = self.diarize_audio(audio_path)
        transcription = self.transcribe_audio(audio_path)
        return self.merge_diarization_and_transcription(diarization, transcription)


speech_processor = SpeechProcessor()
