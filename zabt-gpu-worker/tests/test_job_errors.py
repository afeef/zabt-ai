# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2025-2026 Afeef Janjua
"""A file with no audio track is the uploader's problem, not a worker fault.

It must still fail the RunPod job with the same user-facing message, but carry
a machine-readable ``error_code`` and stay out of Sentry's error stream
(Sentry WORKER-GPU-D). Any other failure keeps the old behaviour.
"""

from unittest.mock import MagicMock, patch

NO_AUDIO_MESSAGE = (
    "The uploaded file contains no audio stream. "
    "Please upload a file with audio (e.g., .mp3, .wav, .m4a, or a video with sound)."
)


def _probe_with_no_audio(*_args, **_kwargs):
    return MagicMock(stdout='{"streams": []}')


def test_validate_audio_stream_raises_coded_user_input_error():
    import pytest

    from src.audio_validation import validate_audio_stream
    from src.job_errors import NoAudioStreamError

    with patch("src.audio_validation.subprocess.run", side_effect=_probe_with_no_audio):
        with pytest.raises(NoAudioStreamError) as excinfo:
            validate_audio_stream("/tmp/video.mp4")

    assert str(excinfo.value) == NO_AUDIO_MESSAGE
    assert excinfo.value.code == "no_audio_stream"
    # Still a ValueError, so existing callers that catch ValueError are unaffected.
    assert isinstance(excinfo.value, ValueError)


def test_user_input_failure_is_a_warning_with_error_code():
    from src.job_errors import NoAudioStreamError, failure_response

    logger = MagicMock()
    with patch("src.job_errors.sentry_sdk.capture_exception") as capture:
        response = failure_response(NoAudioStreamError(), logger)

    assert response == {"error": NO_AUDIO_MESSAGE, "error_code": "no_audio_stream"}
    capture.assert_not_called()
    logger.exception.assert_not_called()
    logger.error.assert_not_called()
    logger.warning.assert_called_once()


def test_other_failures_are_still_reported_to_sentry():
    from src.job_errors import failure_response

    logger = MagicMock()
    exc = RuntimeError("CUDA out of memory")
    with patch("src.job_errors.sentry_sdk.capture_exception") as capture:
        response = failure_response(exc, logger)

    assert response == {"error": "CUDA out of memory"}
    capture.assert_called_once_with(exc)
    logger.exception.assert_called_once()
