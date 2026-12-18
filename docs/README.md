# Docs

How the vehicle was built and why it was built that way. This folder is the
source of the build log linked from the dissertation.

| Path | Contents |
|---|---|
| [build-log.md](build-log.md) | One section per build task: what was done, the checks it passed and the decisions behind it |
| [decisions.md](decisions.md) | Every design decision with its context, consequences and evidence |
| [bom.csv](bom.csv) | Bill of materials with role, spend and per-car cost |
| [plans/](plans/) | Drawings of the perfboard connections, seen from above and from below |
| [figures/](figures/) | Plots and photos used here and in the dissertation |

Figures are generated from the logged data by the code in `analysis/`, so they
can be regenerated from the dataset. Photos published here are cropped and
have their metadata removed.
