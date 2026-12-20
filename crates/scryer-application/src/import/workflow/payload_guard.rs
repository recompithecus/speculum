use std::path::Path;

pub(crate) fn protected_job(item: &str) -> bool {
    item.trim().starts_with("SABnzbd_nzo_nzbfast")
}

pub(crate) fn donor(path: &Path) -> bool {
    path.components().any(|component| {
        let name = component.as_os_str().to_string_lossy().to_ascii_lowercase();
        name.ends_with(".nzbfast-partial")
            || matches!(name.as_str(), ".nzbfast.journal" | ".nzbfast.manifest")
    })
}

pub(crate) fn claimed(
    item: &str,
    client: &str,
    kind: &str,
    record: Option<(&str, &str, &str, &str)>,
) -> bool {
    !protected_job(item) || (kind == "sabnzbd" && record == Some((item, client, kind, "imported")))
}

#[test]
fn only_the_exact_imported_job_can_claim_a_protected_source() {
    let item = "SABnzbd_nzo_nzbfast123";
    let allowed = |claim| claimed(item, "a", "sabnzbd", claim);
    assert!(!allowed(None));
    assert!(!allowed(Some((item, "b", "sabnzbd", "imported"))));
    assert!(!allowed(Some(("other", "a", "sabnzbd", "imported"))));
    for state in ["failed", "import_blocked"] {
        assert!(!allowed(Some((item, "a", "sabnzbd", state))));
    }
    assert!(allowed(Some((item, "a", "sabnzbd", "imported"))));
    assert!(claimed("other", "a", "sabnzbd", None));
}

#[test]
fn recovery_donors_include_nested_and_case_variant_paths() {
    for name in [
        "x.rar.nzbfast-partial",
        "sub/x.mkv.nzbfast-partial",
        ".nzbfast.journal",
        "sub/.NZBFAST.manifest",
        "archive.nzbfast-partial/content.mkv",
    ] {
        assert!(donor(Path::new(name)));
    }
    assert!(!donor(Path::new("job/episode.mkv")));
}
