"""Tests for the CPM engine. Small hand-checkable schedules, so a person can verify every number."""
from datetime import date

import pytest

from ajaxos.services.cpm import Link, ScheduleLoopError, Task, add_workdays, compute, from_index, to_index, workdays_between

MON = date(2026, 3, 2)  # a Monday


def test_calendar_skips_weekends():
    assert add_workdays(MON, 4) == date(2026, 3, 6)  # Friday
    assert add_workdays(MON, 5) == date(2026, 3, 9)  # next Monday
    assert from_index(to_index(date(2026, 3, 7))) == date(2026, 3, 9)  # Saturday rolls to Monday
    assert workdays_between(MON, date(2026, 3, 16)) == 10


def test_simple_chain_and_parallel_branch():
    # A(3) -> B(2) -> D(1);  A -> C(1) -> D.  Critical path is A-B-D; C has 1 day of float.
    tasks = [Task(1, 3), Task(2, 2), Task(3, 1), Task(4, 1)]
    links = [Link(1, 2), Link(2, 4), Link(1, 3), Link(3, 4)]
    r = compute(tasks, links, MON)
    assert r.tasks[1].early_start == MON and r.tasks[1].early_finish == date(2026, 3, 4)
    assert r.tasks[2].early_start == date(2026, 3, 5) and r.tasks[2].early_finish == date(2026, 3, 6)
    assert r.tasks[4].early_start == date(2026, 3, 9)
    assert r.finish == date(2026, 3, 9)
    assert [r.tasks[i].critical for i in (1, 2, 3, 4)] == [True, True, False, True]
    assert r.tasks[3].total_float == 1


def test_lag_and_start_to_start():
    tasks = [Task(1, 5), Task(2, 5)]
    r = compute(tasks, [Link(1, 2, "SS", 2)], MON)
    assert r.tasks[2].early_start == date(2026, 3, 4)  # starts 2 days after A starts


def test_contract_date_gives_negative_float_when_late():
    tasks = [Task(1, 10)]
    r = compute(tasks, [], MON, must_finish_by=date(2026, 3, 11))  # needs to finish 13th, owed 11th
    assert r.tasks[1].total_float == -2 and r.tasks[1].critical


def test_progress_and_data_date():
    # A finished; B started and has 3 days left as of Wednesday; C waits for B.
    tasks = [
        Task(1, 2, actual_start=MON, actual_finish=date(2026, 3, 3)),
        Task(2, 5, remaining=3, actual_start=date(2026, 3, 4)),
        Task(3, 1),
    ]
    r = compute(tasks, [Link(1, 2), Link(2, 3)], data_date=date(2026, 3, 6))
    assert r.tasks[1].total_float is None  # finished work has no float
    assert r.tasks[2].early_finish == date(2026, 3, 10)  # Fri + Mon + Tue
    assert r.tasks[3].early_start == date(2026, 3, 11)


def test_out_of_sequence_and_open_ends_are_reported():
    tasks = [Task(1, 5, actual_start=MON), Task(2, 2, actual_start=date(2026, 3, 3)), Task(3, 1), Task(4, 1)]
    r = compute(tasks, [Link(1, 2), Link(2, 4)], data_date=date(2026, 3, 4))
    assert 2 in r.out_of_sequence
    assert 3 in r.open_starts or 3 in r.open_finishes


def test_logic_loop_is_refused():
    with pytest.raises(ScheduleLoopError):
        compute([Task(1, 1), Task(2, 1)], [Link(1, 2), Link(2, 1)], MON)
