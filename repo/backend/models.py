from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class Speaker(BaseModel):
    id: str
    role: str
    name: str


class TranscriptSegment(BaseModel):
    start: float
    end: float
    speaker: str
    text: str
    artwork_mentions: Optional[List[str]] = None


class Artwork(BaseModel):
    id: str
    title: str
    artist: str
    year: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    position: Optional[Dict[str, float]] = None
    lighting: Optional[Dict[str, Any]] = None


class LightingConfig(BaseModel):
    color_temperature: int
    intensity: float
    angle: Optional[float] = None
    fixture_type: Optional[str] = None


class ExhibitionLayout(BaseModel):
    wall_id: str
    artworks: List[Artwork]
    spacing: float
    layout_pattern: str


class CuratorSummary(BaseModel):
    exhibition_theme: str
    layout_recommendations: List[ExhibitionLayout]
    lighting_configs: Dict[str, LightingConfig]
    commentary_edits: List[Dict[str, str]]
    action_items: List[str]


class MeetingMinutes(BaseModel):
    meeting_id: str
    title: str
    date: datetime
    participants: List[Speaker]
    transcript: List[TranscriptSegment]
    artworks_discussed: List[Artwork]
    summary: Optional[CuratorSummary] = None
    markdown_report: Optional[str] = None
    preview_url: Optional[str] = None


class EmailRequest(BaseModel):
    to: List[str]
    subject: str
    body: str
    attachments: Optional[List[Dict[str, Any]]] = None


class ProcessAudioRequest(BaseModel):
    audio_url: str
    meeting_title: str
    participants: List[Speaker]
