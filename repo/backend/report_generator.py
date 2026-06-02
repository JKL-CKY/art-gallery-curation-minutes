import logging
from typing import Dict, Any, List
from datetime import datetime
from pathlib import Path

from .models import MeetingMinutes, CuratorSummary, Artwork

logger = logging.getLogger(__name__)


class ReportGenerator:
    def generate_markdown_report(
        self,
        minutes: MeetingMinutes,
        preview_url: str
    ) -> str:
        md = []

        md.append(f"# {minutes.title}")
        md.append("")
        md.append(f"**日期**: {minutes.date.strftime('%Y年%m月%d日 %H:%M')}")
        md.append("")
        md.append(f"**参会人员**:")
        for p in minutes.participants:
            md.append(f"- {p.name} ({p.role})")
        md.append("")

        md.append("## 🎨 展览主题")
        md.append("")
        if minutes.summary:
            md.append(minutes.summary.exhibition_theme)
        md.append("")

        md.append("## 🖼️ 展品排布方案")
        md.append("")
        if minutes.summary:
            for layout in minutes.summary.layout_recommendations:
                wall_name = self._get_wall_name(layout.wall_id)
                md.append(f"### {wall_name}")
                md.append("")
                md.append(f"- **排布模式**: {layout.layout_pattern}")
                md.append(f"- **作品间距**: {layout.spacing}cm")
                md.append("")
                md.append("| 作品名称 | 艺术家 | 位置 |")
                md.append("|----------|--------|------|")
                for art in layout.artworks:
                    pos = art.position or {}
                    pos_str = f"x:{pos.get('x', 0)}cm, y:{pos.get('y', 0)}cm"
                    md.append(f"| {art.title} | {art.artist} | {pos_str} |")
                md.append("")

        md.append("## 💡 灯光配置")
        md.append("")
        if minutes.summary:
            md.append("| 作品名称 | 色温(K) | 强度(lux) | 照射角度 | 灯具类型 |")
            md.append("|----------|---------|-----------|----------|----------|")
            for art in minutes.artworks_discussed:
                config = minutes.summary.lighting_configs.get(art.id)
                if config:
                    md.append(
                        f"| {art.title} | {config.color_temperature} | "
                        f"{config.intensity} | {config.angle}° | {config.fixture_type} |"
                    )
            md.append("")

        md.append("## 📝 解说词修改建议")
        md.append("")
        if minutes.summary and minutes.summary.commentary_edits:
            for i, edit in enumerate(minutes.summary.commentary_edits, 1):
                md.append(f"### 修改建议 {i}")
                md.append("")
                md.append(f"**原文**: {edit.get('original', '')}")
                md.append("")
                md.append(f"**修改后**: {edit.get('revised', '')}")
                md.append("")
                md.append(f"**修改原因**: {edit.get('reason', '')}")
                md.append("")

        md.append("## ✅ 待办事项")
        md.append("")
        if minutes.summary and minutes.summary.action_items:
            for item in minutes.summary.action_items:
                md.append(f"- [ ] {item}")
            md.append("")

        md.append("## 🔊 会议文字记录")
        md.append("")
        for seg in minutes.transcript:
            speaker_name = self._get_speaker_name(seg.speaker, minutes.participants)
            md.append(f"**[{seg.start:.1f}s - {seg.end:.1f}s] {speaker_name}**:")
            md.append("")
            md.append(f"> {seg.text}")
            if seg.artwork_mentions:
                md.append("")
                md.append(f"*提及作品: {', '.join(seg.artwork_mentions)}*")
            md.append("")

        md.append("## 🎯 展厅3D预览")
        md.append("")
        md.append(f"[点击查看展厅三维预览]({preview_url})")
        md.append("")
        md.append(f"![展厅预览]({preview_url}/preview.png)")
        md.append("")

        md.append("---")
        md.append("")
        md.append(f"*报告生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}*")
        md.append("")
        md.append("*由美术馆策展会议纪要系统自动生成*")

        return "\n".join(md)

    def _get_wall_name(self, wall_id: str) -> str:
        wall_names = {
            "main_wall": "主墙面",
            "opposite_wall": "对面墙面",
            "side_corridor": "侧廊墙面",
            "north_wall": "北墙",
            "south_wall": "南墙",
            "east_wall": "东墙",
            "west_wall": "西墙"
        }
        return wall_names.get(wall_id, wall_id)

    def _get_speaker_name(self, speaker_id: str, participants: List[Any]) -> str:
        speaker_map = {
            "SPEAKER_00": participants[0].name if len(participants) > 0 else "发言人1",
            "SPEAKER_01": participants[1].name if len(participants) > 1 else "发言人2",
            "SPEAKER_02": participants[2].name if len(participants) > 2 else "发言人3",
            "SPEAKER_03": participants[3].name if len(participants) > 3 else "发言人4",
        }
        return speaker_map.get(speaker_id, speaker_id)


report_generator = ReportGenerator()
