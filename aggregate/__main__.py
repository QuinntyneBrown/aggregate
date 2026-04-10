"""Entry point for `python -m aggregate`."""

from __future__ import annotations

import logging
import sys


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    logger = logging.getLogger(__name__)

    try:
        from aggregate.cli import build_parser, validate_inputs
        from aggregate.handler import AggregateCommandHandler
        from aggregate.services.comment_stripper import CommentStripper
        from aggregate.services.whitespace_stripper import WhitespaceStripper
        from aggregate.services.file_discovery import FileDiscoveryService
        from aggregate.services.code_aggregator import CodeAggregatorService

        args = build_parser().parse_args()
        command = validate_inputs(args)

        comment_stripper = CommentStripper()
        whitespace_stripper = WhitespaceStripper()
        discovery_service = FileDiscoveryService()
        aggregator_service = CodeAggregatorService(
            comment_stripper=comment_stripper,
            whitespace_stripper=whitespace_stripper,
        )

        handler = AggregateCommandHandler(
            discovery_service=discovery_service,
            aggregator_service=aggregator_service,
        )

        exit_code = handler.execute(command)
        sys.exit(exit_code)

    except SystemExit:
        raise
    except Exception as exc:
        logger.error("Fatal error: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
