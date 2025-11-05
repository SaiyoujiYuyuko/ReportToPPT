"""High-level pipeline orchestration."""

from __future__ import annotations

import logging
import pathlib
from typing import Iterable

from .config import AppSettings, load_settings
from .documents import PlainTextLoader, chunk_text
from .openai_client import OpenAIClient
from .pipeline_steps import PipelineContext, Step, default_steps

logger = logging.getLogger(__name__)


class ReportToPPTPipeline:
    """Coordinate the end-to-end processing of reports into PPT content."""

    def __init__(
        self,
        *,
        settings: AppSettings | None = None,
        steps: Iterable[Step] | None = None,
        loader: PlainTextLoader | None = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.client = OpenAIClient(self.settings.openai)
        self.steps = tuple(steps or default_steps())
        self.loader = loader or PlainTextLoader()

    def run(self, report_path: pathlib.Path) -> PipelineContext:
        """Execute the pipeline for a given report.

        Args:
            report_path: Path to the report file.

        Returns:
            PipelineContext: Final context containing generated assets.
        """

        logger.info("Loading report: %s", report_path)
        raw_text = self.loader.load(report_path)

        sections = list(
            chunk_text(
                raw_text,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
                prefix="章节",
            )
        )

        logger.info("Generated %d sections", len(sections))

        context = PipelineContext(client=self.client, sections=sections)

        for step in self.steps:
            logger.info("Running step: %s", step.__class__.__name__)
            step.run(context)

        return context
