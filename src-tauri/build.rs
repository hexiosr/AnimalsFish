use flate2::write::ZlibEncoder;
use flate2::Compression;
use std::collections::hash_map::DefaultHasher;
use std::env;
use std::fs;
use std::hash::{Hash, Hasher};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

fn main() {
    generate_embedded_resources();
    println!("cargo:rerun-if-changed=windows-app-manifest.xml");
    let windows = tauri_build::WindowsAttributes::new()
        .app_manifest(include_str!("windows-app-manifest.xml"));
    let attrs = tauri_build::Attributes::new().windows_attributes(windows);
    tauri_build::try_build(attrs).expect("failed to run tauri-build");
}

fn collect_files(root: &Path, dir: &Path, out: &mut Vec<(String, PathBuf)>) {
    let Ok(rd) = fs::read_dir(dir) else { return };
    for entry in rd.flatten() {
        let path = entry.path();
        let name = entry.file_name();
        let name_str = name.to_string_lossy();
        if name_str.starts_with('.') {
            continue;
        }
        if path.is_dir() {
            collect_files(root, &path, out);
        } else if path.is_file() {
            let rel = path
                .strip_prefix(root)
                .unwrap_or(&path)
                .to_string_lossy()
                .replace('\\', "/");
            out.push((rel, path));
        }
    }
}

fn generate_embedded_resources() {
    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").unwrap());
    let resources_dir = manifest_dir.join("..").join("resources");
    let directml = manifest_dir.join("libs").join("DirectML.dll");
    let out_dir = PathBuf::from(env::var("OUT_DIR").unwrap());
    let out_file = out_dir.join("embedded_resources.rs");

    let mut entries: Vec<(String, PathBuf)> = Vec::new();
    collect_files(&resources_dir, &resources_dir, &mut entries);
    entries.push(("DirectML.dll".to_string(), directml.clone()));
    entries.sort_by(|a, b| a.0.cmp(&b.0));

    // Build fingerprint changes whenever embedded payload changes.
    let mut hasher = DefaultHasher::new();
    for (rel, path) in &entries {
        rel.hash(&mut hasher);
        if let Ok(meta) = fs::metadata(path) {
            meta.len().hash(&mut hasher);
            if let Ok(modified) = meta.modified() {
                if let Ok(t) = modified.duration_since(UNIX_EPOCH) {
                    t.as_nanos().hash(&mut hasher);
                }
            }
        }
    }
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let build_id = format!("{:016x}-{}", hasher.finish(), now);

    let cache_dir = out_dir.join("embedded");
    let _ = fs::remove_dir_all(&cache_dir);
    fs::create_dir_all(&cache_dir).unwrap();

    let mut code = String::new();
    code.push_str("pub static EMBEDDED_RESOURCES: &[(&str, usize, &[u8])] = &[\n");
    for (idx, (rel, path)) in entries.iter().enumerate() {
        let raw = fs::read(path).unwrap_or_default();
        let original_len = raw.len();
        let mut encoder = ZlibEncoder::new(Vec::new(), Compression::best());
        encoder.write_all(&raw).unwrap();
        let packed = encoder.finish().unwrap();
        let cache_file = cache_dir.join(format!("{idx:03}.deflate"));
        fs::write(&cache_file, &packed).unwrap();

        let rel_escaped = rel.replace('\\', "/");
        let abs = cache_file.to_string_lossy().replace('\\', "/");
        code.push_str(&format!(
            "    ({:?}, {}usize, include_bytes!({:?})),\n",
            rel_escaped, original_len, abs
        ));
    }
    code.push_str("];\n");
    code.push_str(&format!("pub const BUILD_ID: &str = {:?};\n", build_id));
    fs::write(&out_file, code).unwrap();

    println!("cargo:rerun-if-changed={}", resources_dir.display());
    println!("cargo:rerun-if-changed={}", directml.display());
    println!("cargo:rerun-if-changed=build.rs");
}