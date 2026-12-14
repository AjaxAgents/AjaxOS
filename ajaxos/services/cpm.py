"""Critical Path Method (CPM) engine - the math P6 does when you press F9.

ELI5: A schedule is a list of jobs and "this can't start until that finishes"
links. CPM walks the list twice:
  1. Forward pass  - starting today, push every job as EARLY as its links allow.
     That gives each job's early start/finish and the project's forecast finish.
  2. Backward pass - starting from the date we owe the owner, pull every job as
     LATE as it can go without making the project late.
The gap between "as early as possible" and "as late as allowed" is the job's
TOTAL FLOAT: how many working days it can slip before the finish date slips.
Jobs with zero (or negative) float are the CRITICAL PATH - if any of them slips,
the whole project slips.

How the math is kept simple: dates are turned into "working-day numbers"
(Monday = n, Tuesday = n+1, ... skipping weekends). A job that starts on day 10
and lasts 3 days occupies days 10, 11, 12, so its finish number is 13 (the
morning after). With that convention every rule is plain addition.

This module is pure Python (no database) so it is easy to test; the
`recompute_project()` helper at the bottom does the database part.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import date, timedelta

# --------------------------------------------------------------------------- working-day calendar

_EPOCH = date(2000, 1, 3)  # a Monday; working-day numbers count from here


def to_index(d: date) -> int:
    """Date -> working-day number. Weekends round forward to the next Monday."""
    days = (d - _EPOCH).days
    weeks, rem = divmod(days, 7)
    return weeks * 5 + min(rem, 5)


def from_index(i: int) -> date:
    """Working-day number -> date (always a weekday)."""
    weeks, rem = divmod(i, 5)
    return _EPOCH + timedelta(days=weeks * 7 + rem)


def workdays_between(a: date, b: date) -> int:
    """How many working days from a to b (negative if b is earlier)."""
    return to_index(b) - to_index(a)


def add_workdays(d: date, n: int) -> date:
    """The date n working days after (or before) a date, skipping weekends and holidays."""
    return from_index(to_index(d) + n)


# --------------------------------------------------------------------------- engine inputs/outputs


@dataclass
class Task:
    """One activity as the engine sees it."""

    id: int
    duration: int  # planned working days (0 = milestone)
    remaining: int | None = None  # working days left, for in-progress work
    actual_start: date | None = None
    actual_finish: date | None = None


@dataclass
class Link:
    """One logic link between two activities: predecessor, successor, type (finish-to-start, start-to-start, finish-to-
    finish) and lag in working days."""
    pred: int
    succ: int
    kind: str = "FS"  # FS, SS or FF (SF is treated as FS)
    lag: int = 0


@dataclass
class TaskResult:
    """What the CPM maths works out for one activity: early and late start/finish, and total float (how many days it can
    slip before the finish date moves)."""
    early_start: date
    early_finish: date  # the last working day of the job (same as start for a milestone)
    late_start: date | None
    late_finish: date | None
    total_float: int | None  # None for finished work
    critical: bool


@dataclass
class CPMResult:
    """The whole schedule's CPM answer: every activity's dates and float, the forecast finish, and the logic problems
    found (open starts/finishes, out-of-sequence work)."""
    tasks: dict[int, TaskResult]
    finish: date  # forecast project finish
    open_starts: list[int] = field(default_factory=list)  # no predecessor (besides the first job)
    open_finishes: list[int] = field(default_factory=list)  # no successor (besides the last job)
    out_of_sequence: list[int] = field(default_factory=list)  # started before a predecessor finished


class ScheduleLoopError(ValueError):
    """The links go round in a circle (A waits for B waits for A) - no schedule is possible."""


# --------------------------------------------------------------------------- the engine


def _topological_order(ids: list[int], links: list[Link]) -> list[int]:
    """Order tasks so every predecessor comes before its successors (Kahn's algorithm)."""
    incoming = {i: 0 for i in ids}
    outgoing: dict[int, list[int]] = defaultdict(list)
    for ln in links:
        if ln.pred in incoming and ln.succ in incoming:
            incoming[ln.succ] += 1
            outgoing[ln.pred].append(ln.succ)
    queue = deque(sorted(i for i, n in incoming.items() if n == 0))
    order: list[int] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for nxt in outgoing[cur]:
            incoming[nxt] -= 1
            if incoming[nxt] == 0:
                queue.append(nxt)
    if len(order) != len(ids):
        stuck = sorted(i for i, n in incoming.items() if n > 0)
        raise ScheduleLoopError(f"Schedule has a logic loop through activities {stuck[:6]}")
    return order


def compute(tasks: list[Task], links: list[Link], data_date: date, must_finish_by: date | None = None) -> CPMResult:
    """Run the forward and backward passes.

    data_date       the day progress was measured ("today"). Unstarted work can't start before it.
    must_finish_by  the contract completion date. Float is measured against it, so a late
                    project shows NEGATIVE float. If omitted, the forecast finish is used.
    """
    by_id = {t.id: t for t in tasks}
    order = _topological_order(list(by_id), links)
    preds: dict[int, list[Link]] = defaultdict(list)
    succs: dict[int, list[Link]] = defaultdict(list)
    for ln in links:
        if ln.pred in by_id and ln.succ in by_id:
            preds[ln.succ].append(ln)
            succs[ln.pred].append(ln)

    dd = to_index(data_date)
    es: dict[int, int] = {}
    ef: dict[int, int] = {}
    out_of_sequence: list[int] = []

    # ---- forward pass: as early as possible ------------------------------------------------
    for tid in order:
        t = by_id[tid]
        if t.actual_finish and t.actual_start:  # done: dates are history, not forecast
            es[tid] = to_index(t.actual_start)
            ef[tid] = to_index(t.actual_finish) + (1 if t.duration > 0 else 0)
        elif t.actual_start:  # in progress: finishes `remaining` days after the data date
            es[tid] = to_index(t.actual_start)
            remaining = t.remaining if t.remaining is not None else t.duration
            ef[tid] = max(dd, es[tid]) + remaining
        else:  # not started: wait for every predecessor, and never start in the past
            start = dd
            for ln in preds[tid]:
                if ln.kind == "SS":
                    start = max(start, es[ln.pred] + ln.lag)
                elif ln.kind == "FF":
                    start = max(start, ef[ln.pred] + ln.lag - t.duration)
                else:  # FS (and SF, treated as FS)
                    start = max(start, ef[ln.pred] + ln.lag)
            es[tid], ef[tid] = start, start + t.duration
        # Started while a finish-to-start predecessor was still open = out of sequence.
        if t.actual_start and any(ln.kind == "FS" and not by_id[ln.pred].actual_finish for ln in preds[tid]):
            out_of_sequence.append(tid)

    project_finish = max(ef.values()) if ef else dd
    target = to_index(must_finish_by) + 1 if must_finish_by else project_finish

    # ---- backward pass: as late as allowed --------------------------------------------------
    lf: dict[int, int] = {}
    ls: dict[int, int] = {}
    for tid in reversed(order):
        t = by_id[tid]
        if t.actual_finish:  # finished work can't be late any more, so it holds nothing back
            lf[tid] = ls[tid] = target
            continue
        work_left = ef[tid] - max(es[tid], dd) if t.actual_start else t.duration
        finish = target
        for ln in succs[tid]:
            s = ln.succ
            if ln.kind == "SS":
                finish = min(finish, ls[s] - ln.lag + work_left)
            elif ln.kind == "FF":
                finish = min(finish, lf[s] - ln.lag)
            else:
                finish = min(finish, ls[s] - ln.lag)
        lf[tid], ls[tid] = finish, finish - work_left

    results: dict[int, TaskResult] = {}
    for tid in order:
        t = by_id[tid]
        done = bool(t.actual_finish)
        last_day = ef[tid] - 1 if ef[tid] > es[tid] else es[tid]
        tf = None if done else lf[tid] - ef[tid]
        results[tid] = TaskResult(
            early_start=from_index(es[tid]),
            early_finish=from_index(last_day),
            late_start=None if done else from_index(ls[tid]),
            late_finish=None if done else from_index(max(lf[tid] - 1, ls[tid])),
            total_float=tf,
            critical=tf is not None and tf <= 0,
        )

    first, last = (order[0], order[-1]) if order else (None, None)
    return CPMResult(
        tasks=results,
        finish=from_index(project_finish - 1),
        open_starts=[i for i in order if not preds[i] and i != first],
        open_finishes=[i for i in order if not succs[i] and i != last],
        out_of_sequence=out_of_sequence,
    )


# --------------------------------------------------------------------------- database glue


def recompute_project(db, project, data_date: date | None = None) -> CPMResult:
    """Load a project's activities and links, run CPM, and save the dates/float back."""
    from sqlmodel import select

    from ..models import Activity, ActivityLink

    acts = db.exec(select(Activity).where(Activity.project_id == project.id)).all()
    links = db.exec(select(ActivityLink).where(ActivityLink.project_id == project.id)).all()
    result = compute(
        [Task(a.id, a.duration_days, a.remaining_days, a.actual_start, a.actual_finish) for a in acts],
        [Link(ln.predecessor_id, ln.successor_id, ln.kind, ln.lag_days) for ln in links],
        data_date or date.today(),
        project.contract_completion,
    )
    for a in acts:
        r = result.tasks[a.id]
        a.early_start, a.early_finish = r.early_start, r.early_finish
        a.late_start, a.late_finish = r.late_start, r.late_finish
        a.total_float, a.is_critical = r.total_float, r.critical
        db.add(a)
    db.commit()
    return result
