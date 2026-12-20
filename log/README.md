# Hours log

| File | One row per | Columns |
|---|---|---|
| `hours.csv` | work session on a task in `planning/project.yaml` | `date,task_id,hours,note` |
| `hours-pending.csv` | work session on a task not yet in the plan | same as `hours.csv` |
| `remaining.csv` | estimate of the work left on a task, on a given day | `date,task_id,remaining_hours,note` |

Hours for a task that is not in the plan yet wait in `hours-pending.csv`. When
the task is added to `project.yaml`, its rows move to `hours.csv`.

At the end of the project the planner compares these hours with the PERT
estimates for Appendix D.
