# Provenance of the openshrimp.net excerpt

| Item | Value |
|---|---|
| Application | openshrimp.net, an IFC modelling web app (private source, proprietary licence) |
| Build tested | `app.652af75b4066.js` as served at https://openshrimp.net/ (Last-Modified 15 December 2026, downloaded 18 December 2026) |
| sha256 of that file | `652af75b4066df4a3d14b3ded86845316e5b95e352d16ba32e4ebc1451575ded` |
| Functions | `osPipeCopy`, `osPipeAssert`, `osPipeNow`, `osPipeHash`, `osPipeReview`, `osPipeReviewed` |
| sha256 of the verbatim excerpt | `ae49050435bbd7157d1c7c59457f7a5331e9c1d3df2c62e328e3cf08a3aa01c9` |

The excerpt is the text between the `BEGIN VERBATIM` and `END VERBATIM` markers in `review.js`:
six complete functions, copied unchanged from the served file. `handoff_test.mjs` recomputes the hash
before running and stops if it differs. While that build is still served, anyone can confirm the
excerpt against it:

```bash
curl -sO https://openshrimp.net/app.652af75b4066.js
node handoff_test.mjs --bundle app.652af75b4066.js
```

The same file declares, in a shared variable list, the value the harness supplies:

```js
osPipeControl={busy:!1,paused:!1,cancelled:!1}
```

## The two gates, as written in the same file

The harness computes the gates from the review results. These are the app's own expressions.

Approved build (a draft build skips it):

```js
osPipeAssert(osPipeReviewed(job,"sources")&&osPipeReviewed(job,"levels"),"Review source revisions and resolve / confirm levels before an approved build")
```

Checked delivery: the validation adds an issue for each review out of date, and a checked export is
refused unless there are no issues at all:

```js
osPipeReviewed(job,"sources")||add("SOURCE_REVIEW","Confirm the chosen source revisions"),osPipeReviewed(job,"levels")||add("LEVEL_REVIEW","Resolve and confirm levels"),osPipeReviewed(job,"scope")||add("SCOPE_REVIEW","Reconcile model completeness against the drawings")
```

```js
mode==="checked"&&osPipeAssert(validation.localReady,"Local release checks failed: "
```

Validation also raises other issues (build state, recognition gaps, requirement profiles and more).
The harness exercises only the three review issues, so its delivery column means "not held by a
review", not "ready to submit".

## What was executed

Only the six excerpted functions run. The harness evaluates the two gates from the three review
results using the expressions above; it does not execute the app's build or export code. Source
digests are recorded by the app's drawing-import path (`osPipeRun`); the app's separate CAD
drawing-set path records no digest and was not tested.
