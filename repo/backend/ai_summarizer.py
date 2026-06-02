import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from .config import settings
from .models import Artwork, LightingConfig, ExhibitionLayout, CuratorSummary

logger = logging.getLogger(__name__)


class AISummarizer:
    def __init__(self):
        self.client = None
        self._initialized = False

    def _initialize(self):
        if self._initialized:
            return
        try:
            from openai import OpenAI
            if settings.openai_api_key:
                self.client = OpenAI(api_key=settings.openai_api_key)
            self._initialized = True
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI client: {e}")
            logger.warning("Using mock mode for AI summarization")

    def generate_curator_summary(
        self,
        transcript: List[Dict[str, Any]],
        participants: List[Dict[str, str]],
        artworks: List[Artwork]
    ) -> CuratorSummary:
        self._initialize()

        if not self.client:
            return self._mock_summary(artworks)

        try:
            transcript_text = "\n".join([
                f"[{seg['speaker']}] {seg['text']}"
                for seg in transcript
            ])

            prompt = self._build_prompt(transcript_text, participants, artworks)

            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位资深美术馆策展人，负责分析策展会议讨论内容并生成专业的布展方案。"
                    },
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )

            result = json.loads(response.choices[0].message.content)
            return self._parse_ai_response(result, artworks)

        except Exception as e:
            logger.error(f"AI summarization error: {e}")
            return self._mock_summary(artworks)

    def _build_prompt(
        self,
        transcript: str,
        participants: List[Dict[str, str]],
        artworks: List[Artwork]
    ) -> str:
        artworks_info = "\n".join([
            f"- {artwork.title} (艺术家: {artwork.artist}, 年份: {artwork.year or '未知'})"
            for artwork in artworks
        ])

        participants_info = "\n".join([
            f"- {p['name']}: {p['role']}"
            for p in participants
        ])

        return f"""
请分析以下策展会议内容，生成专业的布展方案。

参与人员:
{participants_info}

讨论的艺术作品:
{artworks_info}

会议文字记录:
{transcript}

请以JSON格式输出，包含以下字段：
1. exhibition_theme: 展览主题概述
2. layout_recommendations: 展品排布建议，每个墙面包含：
   - wall_id: 墙面标识
   - artworks: 该墙面的作品列表（id, title, position）
   - spacing: 作品间距（厘米）
   - layout_pattern: 排布模式（如：水平线、对称、自由等）
3. lighting_configs: 灯光配置，每件作品包含：
   - color_temperature: 色温（K）
   - intensity: 强度（lux）
   - angle: 照射角度（度）
   - fixture_type: 灯具类型
4. commentary_edits: 解说词修改建议，包含：
   - original: 原文
   - revised: 修改后
   - reason: 修改原因
5. action_items: 待办事项列表
"""

    def _parse_ai_response(
        self,
        result: Dict[str, Any],
        artworks: List[Artwork]
    ) -> CuratorSummary:
        layout_recommendations = []
        for layout in result.get("layout_recommendations", []):
            layout_artworks = []
            for art_data in layout.get("artworks", []):
                artwork = next((a for a in artworks if a.id == art_data["id"]), None)
                if artwork:
                    artwork.position = art_data.get("position", {})
                    layout_artworks.append(artwork)

            layout_recommendations.append(ExhibitionLayout(
                wall_id=layout.get("wall_id", ""),
                artworks=layout_artworks,
                spacing=layout.get("spacing", 50),
                layout_pattern=layout.get("layout_pattern", "水平线")
            ))

        lighting_configs = {}
        for art_id, config in result.get("lighting_configs", {}).items():
            lighting_configs[art_id] = LightingConfig(
                color_temperature=config.get("color_temperature", 4000),
                intensity=config.get("intensity", 500),
                angle=config.get("angle", 45),
                fixture_type=config.get("fixture_type", "轨道射灯")
            )

        return CuratorSummary(
            exhibition_theme=result.get("exhibition_theme", ""),
            layout_recommendations=layout_recommendations,
            lighting_configs=lighting_configs,
            commentary_edits=result.get("commentary_edits", []),
            action_items=result.get("action_items", [])
        )

    def _mock_summary(self, artworks: List[Artwork]) -> CuratorSummary:
        artwork1 = artworks[0] if len(artworks) > 0 else Artwork(
            id="art_001", title="星月夜", artist="文森特·梵高", year="1889"
        )
        artwork2 = artworks[1] if len(artworks) > 1 else Artwork(
            id="art_002", title="向日葵", artist="文森特·梵高", year="1888"
        )
        artwork3 = artworks[2] if len(artworks) > 2 else Artwork(
            id="art_003", title="睡莲", artist="克劳德·莫奈", year="1906"
        )

        artwork1.position = {"x": 200, "y": 150, "width": 120, "height": 90}
        artwork2.position = {"x": 400, "y": 150, "width": 100, "height": 80}
        artwork3.position = {"x": 100, "y": 150, "width": 150, "height": 100}

        return CuratorSummary(
            exhibition_theme="后印象派与印象派的对话——探索光与色彩的艺术表达",
            layout_recommendations=[
                ExhibitionLayout(
                    wall_id="main_wall",
                    artworks=[artwork1],
                    spacing=0,
                    layout_pattern="中心聚焦"
                ),
                ExhibitionLayout(
                    wall_id="opposite_wall",
                    artworks=[artwork2],
                    spacing=0,
                    layout_pattern="中心聚焦"
                ),
                ExhibitionLayout(
                    wall_id="side_corridor",
                    artworks=[artwork3],
                    spacing=30,
                    layout_pattern="水平线"
                )
            ],
            lighting_configs={
                artwork1.id: LightingConfig(
                    color_temperature=4000,
                    intensity=600,
                    angle=45,
                    fixture_type="LED轨道射灯"
                ),
                artwork2.id: LightingConfig(
                    color_temperature=3000,
                    intensity=550,
                    angle=40,
                    fixture_type="暖光轨道灯"
                ),
                artwork3.id: LightingConfig(
                    color_temperature=2700,
                    intensity=350,
                    angle=35,
                    fixture_type="嵌入式洗墙灯"
                )
            },
            commentary_edits=[
                {
                    "original": "梵高的《星月夜》是一幅很有名的画。",
                    "revised": "文森特·梵高的《星月夜》创作于1889年，是后印象派的巅峰之作，以其旋转的笔触和强烈的情感表达著称。",
                    "reason": "增加艺术史背景和专业描述，提升解说词的学术性"
                },
                {
                    "original": "莫奈画了很多睡莲。",
                    "revised": "克劳德·莫奈的《睡莲》系列创作于他生命的最后三十年，是印象派探索光影变化的杰出代表。",
                    "reason": "补充创作背景和艺术价值，丰富观众理解"
                }
            ],
            action_items=[
                "确认《星月夜》的运输和保险安排",
                "联系灯光供应商确认特殊色温灯具的可用性",
                "准备《向日葵》的修复检查",
                "安排侧廊的沉浸式音响系统安装",
                "组织策展团队进行最终布局审核"
            ]
        )


ai_summarizer = AISummarizer()
