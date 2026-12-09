use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::Manager;

struct BackendProcess(Mutex<Option<Child>>);

fn is_port_open(port: u16) -> bool {
    TcpStream::connect(("127.0.0.1", port)).is_ok()
}

fn find_project_root() -> Option<PathBuf> {
    let mut candidates = Vec::new();
    if let Ok(cwd) = std::env::current_dir() {
        candidates.push(cwd.clone());
        if let Some(p) = cwd.parent() {
            candidates.push(p.to_path_buf());
            if let Some(gp) = p.parent() {
                candidates.push(gp.to_path_buf());
            }
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            candidates.push(dir.to_path_buf());
            if let Some(p) = dir.parent() {
                candidates.push(p.to_path_buf());
            }
        }
    }

    for dir in candidates {
        if dir.join(".venv").exists() || dir.join("pyproject.toml").exists() {
            return Some(dir);
        }
    }
    None
}

fn spawn_kroos_backend() -> Option<Child> {
    if is_port_open(8765) {
        return None;
    }

    if let Some(root) = find_project_root() {
        #[cfg(target_os = "windows")]
        let bin = root.join(".venv").join("Scripts").join("kroos.exe");
        #[cfg(not(target_os = "windows"))]
        let bin = root.join(".venv").join("bin").join("kroos");

        if bin.exists() {
            return Command::new(bin)
                .args(["serve", "--host", "127.0.0.1", "--port", "8765"])
                .current_dir(&root)
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .ok();
        }
    }

    // Fallback to `kroos` in global PATH
    Command::new("kroos")
        .args(["serve", "--host", "127.0.0.1", "--port", "8765"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .ok()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let child = spawn_kroos_backend();

    let app = tauri::Builder::default()
        .manage(BackendProcess(Mutex::new(child)))
        .build(tauri::generate_context!())
        .expect("error while building Kroos Tauri application");

    app.run(|app_handle, event| {
        if let tauri::RunEvent::Exit = event {
            if let Some(state) = app_handle.try_state::<BackendProcess>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(mut proc) = guard.take() {
                        let _ = proc.kill();
                    }
                }
            }
        }
    });
}
