"""!d and the division thread posts (post_divisions) send the week's
pairings and the pending matches as two messages, so each is shorter."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from commands import _division_texts
from tournament_actions import send_division_image

CURRENT = [{"player1": "A - X", "player2": "B - Y", "finished": True}]
PENDING = [{"week": 1, "player1": "C - Z", "player2": "D - W", "misreported": False}]


@pytest.mark.asyncio
@pytest.mark.parametrize("split, expected", [
    (True, [(CURRENT, []), ([], PENDING)]),
    (False, [(CURRENT, PENDING)]),
])
async def test_split_sends_pairings_then_pending(split, expected):
    dest = MagicMock()
    dest.send = AsyncMock()
    with patch("tournament_actions.build_division_image", return_value=b"png") as build:
        await send_division_image(dest, "MA", "Auxilia", 5, CURRENT, PENDING, {}, split=split)
    assert [(c.args[3], c.args[4]) for c in build.call_args_list] == expected
    assert dest.send.await_count == len(expected)


@pytest.mark.asyncio
async def test_split_with_only_one_part_sends_one_image():
    dest = MagicMock()
    dest.send = AsyncMock()
    with patch("tournament_actions.build_division_image", return_value=b"png"):
        await send_division_image(dest, "MA", "Auxilia", 5, CURRENT, [], {}, split=True)
        await send_division_image(dest, "MA", "Auxilia", 5, [], PENDING, {}, split=True)
    assert dest.send.await_count == 2


def test_text_version_is_two_messages():
    texts = _division_texts("Meridian Ascension", "Auxilia", 5, CURRENT, PENDING)
    assert texts == ["**🏆 Meridian Ascension · Auxilia** — Week 5\nA - X vs B - Y ✓",
                     "**⏳ Pending:**\nWk 1: C - Z vs D - W"]
    only_pending = _division_texts("Meridian Ascension", "Auxilia", 5, [], PENDING)
    assert only_pending == ["**🏆 Meridian Ascension · Auxilia** — Week 5\n**⏳ Pending:**\nWk 1: C - Z vs D - W"]
