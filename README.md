joemiller/homebrew-taps
=======================

[Homebrew](http://brew.sh) (OSX) Taps for installing various packages.


Available packages ("Formula")
------------------------------

Check the `./Formula` directory for available packages.

Usage
-----

All taps are in the `Formula` subdirectory and can be installed via:

```
$ brew install joemiller/taps/<formula-name>
```

Or:

```
$ brew tap joemiller/taps
$ brew install <formula-name>
```

How formulas are updated
------------------------

The [update formulas](.github/workflows/update-formulas.yaml) workflow runs every 6 hours.
It checks the latest release of each `github.com/joemiller` repo that a formula installs from.
If the release has a higher version, the workflow commits the new version, URLs and SHA-256 sums to this repo.
The source repos do not need write access to this repo.

To update the formulas immediately after a release, start the workflow:

```
$ gh workflow run update-formulas.yaml -R joemiller/homebrew-taps
```

The workflow supports formulas that use these URLs:

- `https://github.com/joemiller/<repo>/releases/download/vX.Y.Z/<asset>`
- `https://github.com/joemiller/<repo>/archive/refs/tags/vX.Y.Z.tar.gz`

If a release is not valid, the workflow does not change that formula and the run fails.
Examples are a missing asset, a wrong checksum, or a tag that is not `vX.Y.Z`.
The workflow still updates the other formulas.

GitHub disables scheduled workflows in public repos after 60 days without repository activity.
To prevent this, the workflow pushes an empty commit when the last commit is more than 45 days old.
If the schedule is disabled anyway, enable it again:

```
$ gh workflow enable update-formulas.yaml -R joemiller/homebrew-taps
```

