"""A division whose schedule holds characters from outside its own player
list (MA season 4: Legatus had Proconsules' pairings) is never posted; the
admins get the reason instead."""
from unittest.mock import AsyncMock, MagicMock, patch

import pandas as pd
import pytest

from match_utils import schedule_players_outside_roster
from tournament_actions import run_post_divisions


def division(roster, schedule):
    """A division tab: player list in column C, then SCHEDULE and the weeks."""
    rows = [[None, None, name, None, None, None] for name in roster]
    rows.append(["SCHEDULE", None, None, None, None, None])
    for i, (p1, p2) in enumerate(schedule):
        rows.append(["Week 1" if i == 0 else None, "Round 1" if i == 0 else None, p1, p2, 0, 0])
    return pd.DataFrame(rows)


LEGATUS = ["Claireleti - Daisy", "Dailey23 - Flubs", "DanieLegend - Belthessa", "Eindeloos - Apache"]
OWN = [("Claireleti - Daisy", "Dailey23 - Flubs"), ("DanieLegend - Belthessa", "Eindeloos - Apache")]
COPIED = [("Azgalor - Broken bones", "Claireleti - Sarxena"), ("Claireleti - Daisy", "Tuff - Calcium")]


def test_own_schedule_passes():
    assert schedule_players_outside_roster(division(LEGATUS, OWN)) == []


def test_names_match_ignoring_case_and_spacing():
    roster = ["GeeForFun  - Evet Quinte", "Eindeloos - Apache"]
    assert schedule_players_outside_roster(division(roster, [("geeforfun - evet quinte", "Eindeloos - Apache")])) == []


def test_copied_schedule_lists_the_outsiders_once_in_order():
    assert schedule_players_outside_roster(division(LEGATUS, COPIED)) == [
        "Azgalor - Broken bones", "Claireleti - Sarxena", "Tuff - Calcium"]


def test_sheet_without_a_player_list_is_never_blocked():
    assert schedule_players_outside_roster(division([], COPIED)) == []


@pytest.mark.asyncio
async def test_post_divisions_skips_the_wrong_division_and_reports_it():
    sheets = {"Legatus": division(LEGATUS, COPIED), "Auxilia": division(LEGATUS, OWN)}
    threads = {"legatus": MagicMock(), "auxilia": MagicMock()}
    channel = MagicMock()
    channel.send = AsyncMock()
    tournaments = [{"name": "Meridian Ascension", "alias": "MA", "url": "u"}]
    with patch("tournament_actions.get_tournament_sheets_async", AsyncMock(return_value=sheets)), \
         patch("tournament_actions.get_division_sheets", return_value=["Legatus", "Auxilia"]), \
         patch("tournament_actions.get_threads_for_channel", return_value=threads), \
         patch("tournament_actions.discord.TextChannel", MagicMock), \
         patch("tournament_actions.send_division_image", AsyncMock()) as send, \
         patch("tournament_actions.asyncio.sleep", AsyncMock()):
        success, not_found, errors = await run_post_divisions(
            destination=channel, tournaments=tournaments, default_week=1,
            tournament_alias="MA", week_raw=1)

    assert success == 1 and not_found == []
    assert [c.args[0] for c in send.call_args_list] == [threads["auxilia"]]
    assert len(errors) == 1 and errors[0].startswith(
        "Legatus not posted: 3 character(s) in its schedule aren't in the division's player list "
        "(Azgalor - Broken bones, Claireleti - Sarxena, Tuff - Calcium)")
