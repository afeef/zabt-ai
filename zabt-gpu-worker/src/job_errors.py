# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2025-2026 Afeef Janjua
"""How a failed job is reported back to RunPod and to Sentry.

User-input failures (e.g. a video with no audio track) still fail the job with
the same message, but carry a machine-readable ``error_code`` the backend
classifies on, and are logged at WARNING instead of being sent to Sentry as
errors: nothing on our side is broken and retrying cannot help.
"""

import logging

import sentry_sdk

NO_AUDIO_STREAM = "no_audio_stream"


class UserInputError(ValueError):
    """The job's input cannot be processed. Subclasses set ``code``."""

    code = "user_input_error"


class NoAudioStreamError(UserInputError):
    code = NO_AUDIO_STREAM

    def __init__(self, message: str | None = None) -> None:
        super().__init__(
            message
            or "The uploaded file contains no audio stream. "
            "Please upload a file with audio (e.g., .mp3, .wav, .m4a, or a video with sound)."
        )


def failure_response(exc: Exception, logger: logging.Logger) -> dict:
    """Log/report ``exc`` and build the handler's failure output.

    RunPod moves the ``error`` key to the job's top-level error (status FAILED)
    and keeps the remaining keys, such as ``error_code``, as its output.
    """
    if isinstance(exc, UserInputError):
        logger.warning("Rejected job input (%s): %s", exc.code, exc)
        return {"error": str(exc), "error_code": exc.code}

    logger.exception("Handler failed")
    sentry_sdk.capture_exception(exc)
    return {"error": str(exc)}
