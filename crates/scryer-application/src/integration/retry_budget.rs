pub(crate) fn exhausted(item: &str, attempts: u32) -> bool {
    item.starts_with("SABnzbd_nzo_nzbfast") && attempts >= 8
}

#[test]
fn only_job_specific_execution_budget_is_bounded() {
    let item = "SABnzbd_nzo_nzbfast123";
    assert!(!exhausted(item, 7));
    assert!(exhausted(item, 8));
    assert!(exhausted(item, u32::MAX));
    assert!(!exhausted("SABnzbd_nzo_123", u32::MAX));
}
