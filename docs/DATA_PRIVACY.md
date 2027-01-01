# Local privacy and controls

Only the behaviour simulator records activity. There is no browser, third-party history, microphone, account or operating-system monitoring. There is no remote event collector. The model downloader and explicit MovieLens research command fetch public assets. No local events or search strings are sent. A user ID is a pseudonym, not authentication. Anyone who can read the Windows project files may access local history. SQLite and exports are not encrypted by this project.

Use 31 to create a profile without giving a real name. Category onboarding is optional. Use 32 to resume an open session or close it with end NUMBER. Close sessions you want eligible for pruning.

Option 42 offers these actions for the selected user.

- export creates a new private JSON in .local. Keep exports private.
- prune takes a positive number of retention days. Confirm with DELETE followed by a space and the selected user ID. Only closed sessions ending before that cutoff are removed. Active hides persist as minimal rules until unhidden or user deletion.
- delete requires the same exact confirmation and deletes the selected account and dependent rows, including stored rankings. Existing independent exports and backups remain separate. This is logical deletion, not a forensic erase.

Retention is manual. The default keeps history until the user requests pruning or deletion. Option 44 removes only the named experiment database after RESET and the exact experiment ID. It cannot target development data. Aggregate synthetic reports remain available. Local export files, personal databases, caches, restricted data and session experiments are excluded from the release ZIP. Do not enter secrets into search queries.

MovieLens 100K is a separate noncommercial research evaluation. Consult the [official conditions](https://files.grouplens.org/datasets/movielens/ml-100k/README). Attribution is required for resulting publications. Redistribution and commercial use require separate permission. No endorsement is implied. Credit goes to GroupLens at the University of Minnesota. F. Maxwell Harper and Joseph A. Konstan (2015), [The MovieLens Datasets: History and Context](https://doi.org/10.1145/2827872). Only aggregate rating errors are shared.
