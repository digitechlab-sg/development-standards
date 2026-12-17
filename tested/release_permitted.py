# Verbatim excerpt of the function tested in the study. Do not edit the lines between the markers.
# Source: Development Standards (private), tools/evidence.py, lines 855-870,
#         tag v1.8.0, commit c8d0e143af92a4ba11d3a4d675b4452a32f0b588.
# The lines between the markers are byte-identical to that source; see PROVENANCE.md for the sha256.
# --- BEGIN VERBATIM ---
def release_permitted(result, *, repo, revision, version) -> bool:
    """For a consumer of `release --json` output: True only if the result says, in the expected form, that this
    exact release (repository, full commit, version, all required) is technically ready AND authorised.
    A missing, malformed or mismatched field reads as not permitted."""
    if not (isinstance(repo, str) and repo and isinstance(revision, str) and revision
            and isinstance(version, str) and version):
        return False
    try:
        rel = result["release"]
        a = rel["authorisation"]
        return (result.get("schema") == "ds-interop/evidence-result@1" and rel["ready"] is True
                and rel["authorised"] is True and rel["permitted"] is True and a["authorised"] is True
                and a["reasons"] == [] and a["repo"] == repo and a["revision"] == revision
                and a["version"] == version)
    except (KeyError, TypeError, AttributeError):
        return False
# --- END VERBATIM ---
