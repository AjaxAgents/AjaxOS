<!-- summary: the Gantt chart, the look-ahead, and the critical-path maths behind them -->
<!-- tools: schedule, lookahead -->
## Schedule and Look-Ahead

The schedule is the plan for the job: every task (an **activity**), how long it takes, and which ones must finish
before others can start (the **links**). It comes from Primavera P6 or Outbuild; AjaxOS keeps a copy in the
[Activity](@ajaxos/models.py:Activity) and [ActivityLink](@ajaxos/models.py:ActivityLink) tables.

### The Gantt chart

[The Schedule page](@ajaxos/static/js/views/schedule.js:render) draws each activity as a bar from start to finish.

- **Red bars are on the critical path:** they have no spare time (zero float). If one slips, the whole job
  finishes late. The darker part of a bar is the work already done.
- Thin grey bars underneath are the **baseline**, the original plan, so you can see what moved.
- Filters (critical, in progress, next 3 or 6 weeks), zoom (week, month or quarter) and which extras to show are
  remembered for you.
- Click a bar to [open the activity](@ajaxos/static/js/views/schedule.js:render.openActivity): its dates, float,
  what it waits for and what waits for it, plus the submittals, RFIs, deliveries and inspections tied to it.
  Schedulers can update progress there, which saves through [update_progress](@ajaxos/api/schedule.py:update_progress)
  and recalculates the dates.

The data comes from [get_schedule](@ajaxos/api/schedule.py:get_schedule) in one go: activities, links and a summary.

### The critical-path maths (what P6 does when you press F9)

The engine is [cpm.py](@ajaxos/services/cpm.py:compute). It works in **working days**: [to_index](@ajaxos/services/cpm.py:to_index)
numbers every weekday so the maths is plain adding and subtracting.

1. **Put the activities in order** so every activity comes after the ones it waits for
   ([_topological_order](@ajaxos/services/cpm.py:_topological_order)). If the links go round in a circle (A waits
   for B waits for A) there's no possible schedule, and AjaxOS says so with a
   [ScheduleLoopError](@ajaxos/services/cpm.py:ScheduleLoopError) instead of guessing.
2. **Forward pass:** walk from the start, giving each activity the earliest date it can start once everything before it
   is done (finish-to-start, start-to-start, finish-to-finish, plus any lag). Work already started keeps its actual dates.
3. **Backward pass:** walk back from the finish, giving each activity the latest date it can start without delaying the end.
4. **Float** is the gap between the two. Zero float means critical.

The result ([CPMResult](@ajaxos/services/cpm.py:CPMResult)) also lists logic problems: activities with no predecessor or
no successor ("open ends") and work that started before what it waits for finished ("out of sequence"). The status
report checks those as rules SCH-1 to SCH-4. [recompute_project](@ajaxos/services/cpm.py:recompute_project) loads a
project, runs the engine and saves the dates back; the **Recalculate** button calls it through
[recalculate](@ajaxos/api/schedule.py:recalculate).

### Look-Ahead: the next 3 or 6 weeks

[The Look-Ahead](@ajaxos/static/js/views/lookahead.js:render) is the sheet a superintendent walks the foremen through
every week. Rows are activities happening soon, grouped by company or area; columns are working days. A shaded square
means "that crew should be working on this that day" according to the live schedule, and red squares are critical
work. It's built from the same schedule data, so it's never out of date.
