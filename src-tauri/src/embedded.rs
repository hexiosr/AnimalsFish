use std::fs;
use std::path::PathBuf;
use std::sync::OnceLock;

include!(concat!(env!("OUT_DIR"), "/embedded_resources.rs"));

static PREPARED: OnceLock<PathBuf> = OnceLock::new();

/// Extract resources embedded in the executable into the app data directory.
/// Used for the standalone single-file exe when no external resources folder exists.
pub fn prepare_runtime_resources() -> PathBuf {
    PREPARED
        .get_or_init(|| {
            let base = crate::model::data_dir();
            ensure_extracted(&base);
            base
        })
        .clone()
}

fn ensure_extracted(base: &std::path::Path) {
    let marker = base.join(".embedded_resources");
    let marker_ok = fs::read_to_string(&marker)
        .map(|s| s.trim() == BUILD_ID)
        .unwrap_or(false);

    for (rel, bytes) in EMBEDDED_RESOURCES {
        let path = base.join(rel);
        let needs_write = if marker_ok {
            fs::metadata(&path)
                .map(|m| m.len() as usize != bytes.len())
                .unwrap_or(true)
        } else {
            true
        };
        if needs_write {
            if let Some(parent) = path.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let _ = fs::write(&path, bytes);
        }
    }
    if !marker_ok {
        let _ = fs::write(marker, BUILD_ID);
    }
}