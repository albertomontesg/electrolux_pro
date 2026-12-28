"""Unit tests for Electrolux Pro utility helpers."""

from datetime import UTC, datetime

from custom_components.electrolux_pro.util import (
    convert_to_snake_case,
    round_to_minute,
    round_to_multiple_of_step,
    round_to_valid_step_int,
)


def test_round_to_minute_rounds_up_and_down() -> None:
    """Test round_to_minute rounds down below 30s and up at or above 30s."""
    dt_down = datetime(2026, 12, 28, 12, 10, 29, tzinfo=UTC)
    assert round_to_minute(dt_down) == datetime(2026, 12, 28, 12, 10, 0, tzinfo=UTC)

    dt_up = datetime(2026, 12, 28, 12, 10, 30, tzinfo=UTC)
    assert round_to_minute(dt_up) == datetime(2026, 12, 28, 12, 11, 0, tzinfo=UTC)


def test_convert_to_snake_case_handles_spaces() -> None:
    """Test convert_to_snake_case lowercases and converts whitespace to underscores."""
    assert convert_to_snake_case("Upper Oven") == "upper_oven"
    assert convert_to_snake_case("AutoMode") == "automode"


def test_rounding_helpers() -> None:
    """Test step rounding helpers including zero-step no-op."""
    assert round_to_multiple_of_step(21.3, 0) == 21.3
    assert round_to_multiple_of_step(21.3, 0.5) == 21.5
    assert round_to_valid_step_int(14.0, 10, 5) == 15
