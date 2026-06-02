import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from .config import settings
from .models import (
    Speaker,
    TranscriptSegment,
    Artwork,
    MeetingMinutes,
    ProcessAudioRequest,
    EmailRequest
)
from .speech_processor import speech_processor
from .ai_summarizer import ai_summarizer
from .report_generator import report_generator
from .email_service import email_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="美术馆策展会议纪要系统",
    description="用于处理美术馆策展会议的全栈应用，支持语音识别、发言人标注、AI摘要生成和3D预览",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

meetings_db: Dict[str, MeetingMinutes] = {}


@app.get("/")
async def root():
    return {
        "message": "美术馆策展会议纪要系统 API",
        "endpoints": {
            "POST /process-audio": "上传并处理会议音频",
            "POST /process-audio-url": "通过URL处理会议音频",
            "GET /meetings": "获取所有会议列表",
            "GET /meetings/{meeting_id}": "获取指定会议详情",
            "POST /meetings/{meeting_id}/send-email": "发送会议纪要邮件",
            "GET /preview/{meeting_id}": "获取3D预览页面"
        }
    }


@app.post("/process-audio")
async def process_audio_upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    meeting_title: str = "策展会议",
    participants: str = "[]"
):
    try:
        import json
        participants_data = json.loads(participants)
    except json.JSONDecodeError:
        participants_data = []

    meeting_id = f"meeting_{uuid.uuid4().hex[:8]}"
    file_location = uploads_dir / f"{meeting_id}_{file.filename}"

    with open(file_location, "wb") as f:
        f.write(await file.read())

    return await _process_audio_internal(
        meeting_id=meeting_id,
        audio_path=str(file_location),
        meeting_title=meeting_title,
        participants_data=participants_data
    )


@app.post("/process-audio-url")
async def process_audio_url(request: ProcessAudioRequest):
    meeting_id = f"meeting_{uuid.uuid4().hex[:8]}"
    participants_data = [p.model_dump() for p in request.participants]

    return await _process_audio_internal(
        meeting_id=meeting_id,
        audio_path=request.audio_url,
        meeting_title=request.meeting_title,
        participants_data=participants_data
    )


async def _process_audio_internal(
    meeting_id: str,
    audio_path: str,
    meeting_title: str,
    participants_data: List[Dict[str, Any]]
):
    participants = [Speaker(**p) for p in participants_data] if participants_data else [
        Speaker(id="1", role="策展人", name="张策展"),
        Speaker(id="2", role="艺术家", name="李艺术家"),
        Speaker(id="3", role="灯光师", name="王灯光师")
    ]

    logger.info(f"Processing audio for meeting: {meeting_id}")

    transcript_data = speech_processor.process_audio_file(audio_path)

    transcript = [
        TranscriptSegment(
            start=seg["start"],
            end=seg["end"],
            speaker=seg["speaker"],
            text=seg["text"],
            artwork_mentions=seg.get("artwork_mentions", [])
        )
        for seg in transcript_data
    ]

    artworks = _extract_artworks_from_transcript(transcript_data)

    meeting_minutes = MeetingMinutes(
        meeting_id=meeting_id,
        title=meeting_title,
        date=datetime.now(),
        participants=participants,
        transcript=transcript,
        artworks_discussed=artworks
    )

    summary = ai_summarizer.generate_curator_summary(
        transcript=transcript_data,
        participants=[p.model_dump() for p in participants],
        artworks=artworks
    )
    meeting_minutes.summary = summary

    preview_url = f"/preview/{meeting_id}"
    meeting_minutes.preview_url = preview_url

    markdown_report = report_generator.generate_markdown_report(
        minutes=meeting_minutes,
        preview_url=preview_url
    )
    meeting_minutes.markdown_report = markdown_report

    meetings_db[meeting_id] = meeting_minutes

    return {
        "meeting_id": meeting_id,
        "title": meeting_title,
        "transcript": transcript_data,
        "artworks": [a.model_dump() for a in artworks],
        "summary": summary.model_dump(),
        "markdown_report": markdown_report,
        "preview_url": preview_url
    }


def _extract_artworks_from_transcript(
    transcript_data: List[Dict[str, Any]]
) -> List[Artwork]:
    artwork_db = {
        "星月夜": Artwork(
            id="art_001",
            title="星月夜",
            artist="文森特·梵高",
            year="1889",
            description="后印象派代表作，以旋转的笔触表现夜空的动感",
            image_url="https://images.unsplash.com/photo-1578321272176-b7bbc0679853?w=400"
        ),
        "向日葵": Artwork(
            id="art_002",
            title="向日葵",
            artist="文森特·梵高",
            year="1888",
            description="梵高最著名的静物系列之一，表现强烈的生命力",
            image_url="https://images.unsplash.com/photo-1597848212624-a19eb35e2651?w=400"
        ),
        "睡莲": Artwork(
            id="art_003",
            title="睡莲",
            artist="克劳德·莫奈",
            year="1906",
            description="印象派大师莫奈的经典系列作品",
            image_url="https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=400"
        ),
        "Starry Night": Artwork(
            id="art_001",
            title="星月夜",
            artist="文森特·梵高",
            year="1889",
            description="后印象派代表作，以旋转的笔触表现夜空的动感",
            image_url="https://images.unsplash.com/photo-1578321272176-b7bbc0679853?w=400"
        ),
        "Sunflowers": Artwork(
            id="art_002",
            title="向日葵",
            artist="文森特·梵高",
            year="1888",
            description="梵高最著名的静物系列之一，表现强烈的生命力",
            image_url="https://images.unsplash.com/photo-1597848212624-a19eb35e2651?w=400"
        ),
        "Water Lilies": Artwork(
            id="art_003",
            title="睡莲",
            artist="克劳德·莫奈",
            year="1906",
            description="印象派大师莫奈的经典系列作品",
            image_url="https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=400"
        )
    }

    mentioned_artworks = set()
    for seg in transcript_data:
        for mention in seg.get("artwork_mentions", []):
            mentioned_artworks.add(mention)

    artworks = []
    for mention in mentioned_artworks:
        if mention in artwork_db:
            artworks.append(artwork_db[mention])

    if not artworks:
        artworks = list(artwork_db.values())[:3]

    return artworks


@app.get("/meetings")
async def get_meetings():
    return {
        "meetings": [
            {
                "meeting_id": mid,
                "title": m.title,
                "date": m.date.isoformat(),
                "participants": [p.model_dump() for p in m.participants]
            }
            for mid, m in meetings_db.items()
        ]
    }


@app.get("/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    meeting = meetings_db.get(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@app.post("/meetings/{meeting_id}/send-email")
async def send_meeting_email(meeting_id: str, request: EmailRequest):
    meeting = meetings_db.get(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    success = email_service.send_meeting_minutes(
        to=request.to,
        meeting_title=meeting.title,
        markdown_report=meeting.markdown_report or "",
        preview_url=meeting.preview_url or ""
    )

    return {"success": success, "message": "Email sent" if success else "Email send failed"}


@app.get("/preview/{meeting_id}")
async def get_preview(meeting_id: str):
    meeting = meetings_db.get(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    return {
        "meeting_id": meeting_id,
        "title": meeting.title,
        "artworks": [a.model_dump() for a in meeting.artworks_discussed],
        "layout": meeting.summary.layout_recommendations if meeting.summary else [],
        "lighting": meeting.summary.lighting_configs if meeting.summary else {}
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.app_host,
        port=settings.app_port
    )
