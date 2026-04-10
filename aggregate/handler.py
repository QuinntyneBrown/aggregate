"""Command handler that orchestrates the aggregation pipeline."""

from __future__ import annotations

import logging
import traceback
from typing import Optional

from aggregate.cli import AggregateCommand
from aggregate.services.code_aggregator import CodeAggregatorService
from aggregate.services.file_discovery import FileDiscoveryService


class AggregateCommandHandler:

    def __init__(
        self,
        discovery_service: FileDiscoveryService,
        aggregator_service: CodeAggregatorService,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._discovery_service = discovery_service
        self._aggregator_service = aggregator_service
        self._logger = logger or logging.getLogger(__name__)

    def execute(self, command: AggregateCommand) -> int:
        try:
            self._logger.info("Discovering files in %s...", command.path)
            files = self._discovery_service.discover_files(
                command.path, command.ignore or None
            )

            self._logger.info("Found %d file(s). Aggregating...", len(files))
            result = self._aggregator_service.aggregate(
                files=files,
                repository_path=command.path,
                output_path=command.output,
                strip_comments=command.strip_comments,
                strip_whitespace=command.strip_whitespace,
            )

            self._logger.info(
                "Aggregation complete. Output written to %s", command.output
            )
            return 0

        except Exception as exc:
            self._logger.error("An error occurred during aggregation: %s", exc)
            self._logger.debug(traceback.format_exc())
            return 1
