"""Processing steps for converting reports into PPT content."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol

from .documents import DocumentSection
from .openai_client import ChatMessage, OpenAIClient


class Step(Protocol):
    """Processing step interface."""

    def run(self, context: "PipelineContext") -> None: ...


@dataclass(slots=True)
class PipelineContext:
    """Shared state across processing steps."""

    client: OpenAIClient
    sections: list[DocumentSection]
    directory_outline: str | None = None
    key_points: str | None = None
    ppt_outline: str | None = None
    ppt_pages: list[str] | None = None
    ppt_design: str | None = None
    presenter_notes: list[str] | None = None


class DirectoryExtractionStep:
    """Generate a structural outline of the report."""

    def __init__(self, prompt_template: str | None = None) -> None:
        self.prompt_template = prompt_template or (
            "根据以下报告片段生成包含层级的目录结构，以 JSON 列表形式返回。"
        )

    def run(self, context: PipelineContext) -> None:
        merged_text = "\n\n".join(section.content for section in context.sections[:5])
        prompt = f"{self.prompt_template}\n\n{merged_text[:8000]}"
        context.directory_outline = context.client.chat_completion(
            [
                ChatMessage(role="system", content="你是一个专业的报告分析助手。"),
                ChatMessage(role="user", content=prompt),
            ]
        )


class KeyInfoExtractionStep:
    """Extract key facts and insights from the report."""

    def __init__(self, max_sections: int = 10) -> None:
        self.max_sections = max_sections

    def run(self, context: PipelineContext) -> None:
        summaries: list[str] = []
        for section in context.sections[: self.max_sections]:
            prompt = (
                "请从以下内容中提炼关键事实、数据、结论，"
                "以项目符号的形式输出，保留数字与单位。\n\n"
                f"标题：{section.title}\n内容：{section.content[:4000]}"
            )
            summary = context.client.chat_completion(
                [
                    ChatMessage(role="system", content="你是一个专业的商业分析师。"),
                    ChatMessage(role="user", content=prompt),
                ],
                max_tokens=800,
            )
            summaries.append(f"## {section.title}\n{summary}")
        context.key_points = "\n\n".join(summaries)


class PPTOutlineGenerationStep:
    """Generate a slide-by-slide outline based on key insights."""

    def run(self, context: PipelineContext) -> None:
        if not context.key_points:
            raise ValueError("Key points must be available before generating outline")

        prompt = (
            "根据以下关键信息，为汇报生成一个 PPT 大纲，"
            "输出为 JSON 数组，每个元素包含 `title`、`objectives`（要点列表）。\n\n"
            f"{context.key_points[:8000]}"
        )

        context.ppt_outline = context.client.chat_completion(
            [
                ChatMessage(role="system", content="你是资深的演示文稿设计师。"),
                ChatMessage(role="user", content=prompt),
            ],
            max_tokens=1000,
        )


class SlideContentGenerationStep:
    """Fill slide content by revisiting original sections."""

    def __init__(self, per_slide_max_tokens: int = 1000) -> None:
        self.per_slide_max_tokens = per_slide_max_tokens

    def run(self, context: PipelineContext) -> None:
        if not context.ppt_outline:
            raise ValueError("PPT outline must be generated before slide content")

        prompt = (
            "根据 PPT 大纲与原始内容片段，为每一页生成详细内容，包括标题、核心要点、数据引用。"
            "返回 Markdown，每页使用二级标题。"
        )

        outline = context.ppt_outline[:8000]
        source_text = "\n\n".join(section.content for section in context.sections[:15])[:12000]

        result = context.client.chat_completion(
            [
                ChatMessage(role="system", content="你是 PPT 内容撰写专家。"),
                ChatMessage(
                    role="user",
                    content=f"{prompt}\n\nPPT 大纲：\n{outline}\n\n原始内容片段：\n{source_text}",
                ),
            ],
            max_tokens=self.per_slide_max_tokens,
        )

        context.ppt_pages = [page.strip() for page in result.split("\n\n## ") if page.strip()]


class PPTDesignStep:
    """Generate design guidance for slides."""

    def __init__(self, style_hint: str | None = None) -> None:
        self.style_hint = style_hint or "现代科技风格，重点突出数据与对比。"

    def run(self, context: PipelineContext) -> None:
        if not context.ppt_outline:
            raise ValueError("PPT outline must exist before design suggestions")

        prompt = (
            "针对以下 PPT 大纲，结合风格提示，给出设计指令，包括配色、字体、布局建议。"
            "输出 JSON，字段包含 `global_theme`、`slides`（数组，每页的颜色与布局建议）。\n\n"
            f"风格提示：{self.style_hint}\n\n大纲：{context.ppt_outline[:6000]}"
        )

        context.ppt_design = context.client.chat_completion(
            [
                ChatMessage(role="system", content="你是演示文稿视觉设计专家。"),
                ChatMessage(role="user", content=prompt),
            ],
            max_tokens=900,
        )


class PresenterNotesStep:
    """Generate presenter notes for each slide."""

    def run(self, context: PipelineContext) -> None:
        if not context.ppt_pages:
            raise ValueError("Slide content must be generated before presenter notes")

        prompt = (
            "请根据以下幻灯片内容生成讲稿，每页提供 3-5 条讲解要点，中文输出。"
        )

        slides_markdown = "\n\n".join(context.ppt_pages)[:12000]

        notes = context.client.chat_completion(
            [
                ChatMessage(role="system", content="你是资深企业培训讲师。"),
                ChatMessage(
                    role="user",
                    content=f"{prompt}\n\n幻灯片内容：\n{slides_markdown}",
                ),
            ],
            max_tokens=1000,
        )

        context.presenter_notes = [note.strip() for note in notes.split("\n\n") if note.strip()]


def default_steps(style_hint: str | None = None) -> Iterable[Step]:
    """Return the default ordered steps for the pipeline."""

    return (
        DirectoryExtractionStep(),
        KeyInfoExtractionStep(),
        PPTOutlineGenerationStep(),
        SlideContentGenerationStep(),
        PPTDesignStep(style_hint=style_hint),
        PresenterNotesStep(),
    )
