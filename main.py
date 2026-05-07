from __future__ import annotations

import json
import os
import shutil
import sys
import time
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

def configure_python_paths() -> None:
    """Configure Python paths when running from a moved Python install."""
    python_version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    
    # Set PYTHONHOME and PYTHONPATH to fix "could not find platform independent libraries" error
    if not os.environ.get('PYTHONHOME'):
        # Find the base Python installation directory
        base_executable = getattr(sys, '_base_executable', sys.executable)
        base_dir = Path(base_executable).parent.parent if hasattr(sys, '_base_executable') else Path(sys.executable).parent
        
        # Look for the Lib directory containing the standard library
        possible_lib_paths = [
            base_dir / "Lib",
            base_dir / "lib",
            base_dir / "Lib" / "site-packages",
            Path(sys.executable).parent / "Lib",
            Path(sys.executable).parent / "lib",
        ]
        
        lib_path = None
        for lib_candidate in possible_lib_paths:
            if (lib_candidate / "os.py").exists() or (lib_candidate / "site.py").exists():
                lib_path = str(lib_candidate.parent) if lib_candidate.name in ["site-packages"] else str(lib_candidate)
                break
        
        if lib_path:
            # Set PYTHONHOME to point to the Python installation directory
            python_home = Path(lib_path).parent if Path(lib_path).name in ['Lib', 'lib'] else Path(lib_path)
            os.environ['PYTHONHOME'] = str(python_home)
            
            # Insert the library path at the beginning of sys.path
            if lib_path not in sys.path:
                sys.path.insert(0, lib_path)
                
            # On Windows, also check for DLLs directory
            dlls_path = Path(lib_path).parent / "DLLs"
            if dlls_path.exists() and str(dlls_path) not in sys.path:
                sys.path.insert(0, str(dlls_path))
                
            # Also set PYTHONPATH to help subprocesses find libraries
            python_path_list = [lib_path] + sys.path[1:]
            os.environ['PYTHONPATH'] = os.pathsep.join(python_path_list)

def configure_tcl_tk_paths() -> None:
    """Help Tkinter find Tcl/Tk when a venv points at a moved Python install."""
    tcl_env = os.environ.get("TCL_LIBRARY")
    tk_env = os.environ.get("TK_LIBRARY")
    if tcl_env and tk_env and Path(tcl_env).exists() and Path(tk_env).exists():
        return

    version_mm = f"{sys.version_info.major}{sys.version_info.minor}"
    local_appdata = Path(os.environ.get("LOCALAPPDATA", "")) if os.environ.get("LOCALAPPDATA") else None

    candidates = [
        Path(sys.base_prefix),
        Path(sys.exec_prefix),
        Path(sys.prefix),
        Path(sys.executable).resolve().parent.parent,
        Path(f"C:/Program Files/Python{sys.version_info.major}{sys.version_info.minor}"),
    ]
    if local_appdata is not None:
        candidates.append(local_appdata / "Programs" / "Python" / f"Python{version_mm}")

    pyvenv_candidates = [
        Path(sys.prefix) / "pyvenv.cfg",
        Path(sys.executable).resolve().parent.parent / "pyvenv.cfg",
    ]
    for pyvenv_cfg in pyvenv_candidates:
        if not pyvenv_cfg.exists():
            continue
        for line in pyvenv_cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in {"base-prefix", "base-exec-prefix", "home"}:
                v = value.strip()
                if v:
                    candidates.append(Path(v))

    seen: set[Path] = set()
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate in seen:
            continue
        seen.add(candidate)

        layouts = [
            (candidate / "tcl" / "tcl8.6", candidate / "tcl" / "tk8.6"),
            (candidate / "Lib" / "tcl8.6", candidate / "Lib" / "tk8.6"),
        ]
        for tcl_dir, tk_dir in layouts:
            if (tcl_dir / "init.tcl").exists() and (tk_dir / "tk.tcl").exists():
                os.environ["TCL_LIBRARY"] = str(tcl_dir)
                os.environ["TK_LIBRARY"] = str(tk_dir)
                return


        layouts = [
            (candidate / "tcl" / "tcl8.6", candidate / "tcl" / "tk8.6"),
            (candidate / "Lib" / "tcl8.6", candidate / "Lib" / "tk8.6"),
        ]
        for tcl_dir, tk_dir in layouts:
            if (tcl_dir / "init.tcl").exists() and (tk_dir / "tk.tcl").exists():
                os.environ["TCL_LIBRARY"] = str(tcl_dir)
                os.environ["TK_LIBRARY"] = str(tk_dir)
                return


configure_python_paths()
configure_tcl_tk_paths()

import tkinter as tk
from tkinter import filedialog, messagebox, ttk


APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
ASSETS_DIR = RESOURCE_DIR / "assets"
WINDOW_ICON_FILE = ASSETS_DIR / "logo.ico"
PROFILES_DIR = APP_DIR / "profiles"
CONFIG_FILE = APP_DIR / "app_config.json"
RPGAPP_DIR = Path("C:/rpgapp")
RPGAPP_PROFILES_DIR = RPGAPP_DIR / "profiles"
RPGAPP_DLCS_DIR = RPGAPP_DIR / "DLCs"

REQUIRED_GAME_TAIL = ["steamapps", "common", "euro truck simulator 2"]
DEFAULT_CONFIG = {"save_profiles_path": "", "game_path": "", "language": "zh"}
BACKUP_FILE_NAMES = ["config.cfg", "config_local.cfg", "controls.sii"]

# 直接在此维护需要屏蔽的 DLC 文件名或 glob。
DLC_FILES_TO_HIDE = [
    "dlc_polar.scs",
    "dlc_wielton.scs",
    "dlc_volvo_construction.scs",
    "dlc_trailers.scs",
    "dlc_oversize.scs",
    "dlc_michelin.scs",
    "dlc_kogel.scs",
    "dlc_kassbohrer.scs",
    "dlc_jcb.scs",
    "dlc_heavy_cargo.scs",
    "dlc_goodyear.scs",
    "dlc_actros_tuning.scs",
    "dlc_greece.scs",
    "dlc_balkan_w.scs",
    "dlc_feldbinder.scs",
    "dlc_krone.scs",
    "dlc_iberia.scs",
    "dlc_north.scs",
    "dlc_balt.scs",
    "dlc_fr.scs",
    "dlc_it.scs",
    "dlc_east.scs",
    "dlc_balkan_e.scs",
]

# Enhanced colors with more tech feel
C_BG = "#0A0F25"          # Darker, more space-like
C_BG_PANEL = "#162447"    # Deep blue panel
C_BG_PANEL_DARK = "#121D3B" # Darker panel
C_BORDER = "#00F0FF"      # Cyan border for tech feel
C_TEXT = "#E6F7FF"        # Light blue-white text
C_TEXT_MID = "#A3D9FF"    # Mid-blue text
C_ACCENT = "#00FFFF"      # Bright cyan accent
C_ACCENT_SOFT = "#00B3CC" # Softer cyan
C_GLOW = "#00F0FF"        # Glowing cyan
C_DANGER = "#FF4D6D"      # Modern red
C_HIGHLIGHT = "#00BFFF"   # Deep sky blue for highlights
C_TECH_GREEN = "#00FFA8"  # Tech green for success messages

TEXTS = {
    "zh": {
        "app_title": "欧卡线下接档器",
        "app_name": "欧卡线下接档器",
        "app_subtitle": "线下活动存档快速部署 / DLC 屏蔽（实时日志）",
        "developer_info": "开发者：喜之郎，有问题联系QQ ：168329908",
        "splash_subtitle": "离线活动存档快速部署 / 实时日志",
        "path_config": "当前路径配置",
        "edit_paths": "修改路径",
        "game_path": "游戏路径:",
        "save_path": "存档路径:",
        "install_archive": "安装存档",
        "uninstall_archive": "卸载存档",
        "backup_config": "修改路径设置",
        "clear_log": "清空日志",
        "exit": "退出",
        "status": "状态:",
        "hint": "提示：安装会解压接档包到存档 profiles；卸载会删除本次刚安装的存档。",
        "logs": "实时日志",
        "ready": "就绪",
        "language_button": "English",
        "zip_title": "选择接档包",
        "zip_found": "检测到 {count} 个 ZIP 接档包",
        "zip_prompt": "请选择安装一个，或直接全部安装。",
        "zip_select": "安装选中",
        "zip_all": "全部安装",
        "cancel": "取消",
        "not_selected_title": "未选择",
        "not_selected_msg": "请先选择一个接档包。",
        "close_block_status": "请先卸载存档",
        "close_block_log": "关闭已拦截：必须先点击“卸载存档”，卸载完成后才能退出接档器。",
        "close_block_title": "不能关闭",
        "close_block_msg": "当前已安装存档，必须先点击“卸载存档”，卸载完成后才能关闭接档器。",
        "config_title_force": "启动配置（必填）",
        "config_title": "修改路径配置",
        "config_heading": "请先设置存档路径和游戏路径",
        "config_help": "路径配置说明:\n1. 存档路径: 必须以 profiles 结尾（例如: .../Euro Truck Simulator 2/profiles）\n2. 游戏路径: 必须以 steamapps/common/Euro Truck Simulator 2 结尾",
        "save_path_label": "存档路径",
        "game_path_label": "游戏路径",
        "browse": "选择",
        "browse_save_title": "选择存档 profiles 路径",
        "browse_game_title": "选择游戏路径",
        "validation_title": "路径校验未通过",
        "exit_config_msg": "必须先配置路径才能进入接档器，是否退出程序？",
        "save_continue": "保存并继续",
        "config_saved": "路径配置已保存。",
        "language_switched": "语言已切换为中文。",
        "install_canceled_status": "已取消",
        "install_canceled_log": "已取消安装接档包。",
        "no_zip_status": "无接档包",
        "no_zip_log": "profiles 目录未检测到 zip 接档包。",
        "extracting_status": "解压中",
        "extracting_progress_status": "解压中 ({idx}/{total})",
        "install_target_log": "本次安装目标: {count} 个 ZIP 包。",
        "install_start_log": "进度：开始处理第 {idx}/{total} 个接档包 -> {name}",
        "zip_missing_log": "接档包不存在，已跳过: {path}",
        "removed_existing_dir_log": "已删除同名存档文件夹：{path}",
        "removed_existing_file_log": "已删除同名文件：{path}",
        "extract_done_log": "解压完成：{name} -> {dest}，共 {count} 个文件。",
        "zip_top_level_log": "压缩包顶层目录：{names}",
        "backup_restore_log": "备份恢复：{name} 已覆盖 {count} 个文件。",
        "backup_restore_missed_log": "备份恢复：以下文件无备份可覆盖 -> {names}",
        "install_item_done_log": "进度：第 {idx}/{total} 个接档包处理完成。",
        "extract_failed_one_log": "解压失败：{name}，原因：{reason}",
        "extract_done_status": "解压完成",
        "install_done_log": "安装完成：成功 {success} 个，累计 {total_files} 个文件。",
        "installed_recorded_log": "已记录本次安装存档，卸载时将删除：{names}",
        "partial_done_status": "部分完成",
        "partial_done_log": "部分完成：成功 {success} 个，失败 {failed} 个，累计 {total_files} 个文件。",
        "extract_failed_status": "解压失败",
        "install_failed_none_log": "安装失败：没有任何 ZIP 包成功解压。",
        "extract_failed_log": "解压失败：{reason}",
        "invalid_path_status": "路径无效",
        "no_uninstall_status": "无可卸载存档",
        "uninstalling_status": "卸载中",
        "uninstall_partial_failed_status": "卸载部分失败",
        "uninstall_done_status": "卸载完成",
        "choose_mask_dir_status": "待选择屏蔽目录",
        "dlc_empty_status": "DLC 列表为空",
        "dlc_masking_status": "DLC 屏蔽处理中",
        "dlc_mask_done_status": "DLC 屏蔽完成",
        "dlc_mask_failed_status": "DLC 屏蔽失败",
    },
    "en": {
        "app_title": "ETS2 Offline Profile Manager - Tkinter",
        "app_name": "ETS2 Offline Profile Manager",
        "app_subtitle": "Offline event profile deployment / DLC masking (live log)",
        "developer_info": "Developer: Xizhilang, contact QQ: 168329908",
        "splash_subtitle": "Offline event profile deployment / live log",
        "path_config": "Current Path Configuration",
        "edit_paths": "Edit Paths",
        "game_path": "Game Path:",
        "save_path": "Save Path:",
        "install_archive": "Install Profile",
        "uninstall_archive": "Uninstall Profile",
        "backup_config": "Edit Path Settings",
        "clear_log": "Clear Log",
        "exit": "Exit",
        "status": "Status:",
        "hint": "Tip: install extracts profile packages into profiles; uninstall removes the profiles installed this session.",
        "logs": "Live Log",
        "ready": "Ready",
        "language_button": "中文",
        "zip_title": "Select Profile Package",
        "zip_found": "Found {count} ZIP profile package(s)",
        "zip_prompt": "Choose one package to install, or install all.",
        "zip_select": "Install Selected",
        "zip_all": "Install All",
        "cancel": "Cancel",
        "not_selected_title": "Nothing Selected",
        "not_selected_msg": "Please select a profile package first.",
        "close_block_status": "Uninstall first",
        "close_block_log": "Close blocked: click Uninstall Profile first, then exit after uninstall completes.",
        "close_block_title": "Cannot Close",
        "close_block_msg": "A profile is currently installed. You must click Uninstall Profile and finish uninstalling before closing.",
        "config_title_force": "Startup Configuration (Required)",
        "config_title": "Edit Path Configuration",
        "config_heading": "Set save and game paths first",
        "config_help": "Path requirements:\n1. Save path must end with profiles (for example: .../Euro Truck Simulator 2/profiles)\n2. Game path must end with steamapps/common/Euro Truck Simulator 2",
        "save_path_label": "Save Path",
        "game_path_label": "Game Path",
        "browse": "Browse",
        "browse_save_title": "Select save profiles path",
        "browse_game_title": "Select game path",
        "validation_title": "Path Validation Failed",
        "exit_config_msg": "Paths must be configured before entering the manager. Exit the app?",
        "save_continue": "Save and Continue",
        "config_saved": "Path configuration saved.",
        "language_switched": "Language switched to English.",
        "install_canceled_status": "Canceled",
        "install_canceled_log": "Profile package installation canceled.",
        "no_zip_status": "No packages",
        "no_zip_log": "No ZIP profile packages were found in the profiles directory.",
        "extracting_status": "Extracting",
        "extracting_progress_status": "Extracting ({idx}/{total})",
        "install_target_log": "Install target: {count} ZIP package(s).",
        "install_start_log": "Progress: processing package {idx}/{total} -> {name}",
        "zip_missing_log": "Profile package does not exist, skipped: {path}",
        "removed_existing_dir_log": "Removed existing profile folder with the same name: {path}",
        "removed_existing_file_log": "Removed existing file with the same name: {path}",
        "extract_done_log": "Extracted: {name} -> {dest}, {count} file(s).",
        "zip_top_level_log": "ZIP top-level folder(s): {names}",
        "backup_restore_log": "Backup restore: {name} overwritten with {count} file(s).",
        "backup_restore_missed_log": "Backup restore: no backup available for -> {names}",
        "install_item_done_log": "Progress: package {idx}/{total} completed.",
        "extract_failed_one_log": "Extract failed: {name}, reason: {reason}",
        "extract_done_status": "Extracted",
        "install_done_log": "Install complete: {success} succeeded, {total_files} total file(s).",
        "installed_recorded_log": "Recorded installed profile(s); uninstall will delete: {names}",
        "partial_done_status": "Partially complete",
        "partial_done_log": "Partially complete: {success} succeeded, {failed} failed, {total_files} total file(s).",
        "extract_failed_status": "Extract failed",
        "install_failed_none_log": "Install failed: no ZIP packages were extracted successfully.",
        "extract_failed_log": "Extract failed: {reason}",
        "invalid_path_status": "Invalid paths",
        "no_uninstall_status": "Nothing to uninstall",
        "uninstalling_status": "Uninstalling",
        "uninstall_partial_failed_status": "Uninstall partially failed",
        "uninstall_done_status": "Uninstalled",
        "choose_mask_dir_status": "Choose mask folder",
        "dlc_empty_status": "DLC list is empty",
        "dlc_masking_status": "Masking DLC",
        "dlc_mask_done_status": "DLC masking complete",
        "dlc_mask_failed_status": "DLC masking failed",
    },
}


def ensure_bootstrap() -> None:
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def set_window_icon(window: tk.Tk | tk.Toplevel) -> None:
    if WINDOW_ICON_FILE.exists():
        try:
            window.iconbitmap(str(WINDOW_ICON_FILE))
        except tk.TclError:
            pass


@contextmanager
def silence_stderr() -> Iterator[None]:
    """Temporarily silence native stderr output (e.g. Qt warning spam)."""
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    saved_stderr_fd = os.dup(2)
    try:
        os.dup2(devnull_fd, 2)
        yield
    finally:
        os.dup2(saved_stderr_fd, 2)
        os.close(saved_stderr_fd)
        os.close(devnull_fd)


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def norm_parts(path_text: str) -> list[str]:
    text = path_text.replace("\\", "/").strip().strip("/")
    if not text:
        return []
    return [p.lower() for p in text.split("/") if p]


def validate_save_profiles_path(path_text: str) -> tuple[bool, str]:
    p = Path(path_text).expanduser()
    if not p.exists() or not p.is_dir():
        return False, "存档路径不存在或不是文件夹。"
    if p.name.lower() != "profiles":
        return False, "存档路径必须以 profiles 结尾。"
    return True, ""


def validate_game_path(path_text: str) -> tuple[bool, str]:
    p = Path(path_text).expanduser()
    if not p.exists() or not p.is_dir():
        return False, "游戏路径不存在或不是文件夹。"
    parts = norm_parts(str(p))
    if len(parts) < len(REQUIRED_GAME_TAIL) or parts[-3:] != REQUIRED_GAME_TAIL:
        return False, "游戏路径必须以 steamapps/common/Euro Truck Simulator 2 结尾。"
    return True, ""


def load_config() -> dict[str, str]:
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "save_profiles_path": str(data.get("save_profiles_path", "") or ""),
                "game_path": str(data.get("game_path", "") or ""),
                "language": str(data.get("language", "zh") or "zh"),
            }
    except Exception:
        pass
    return DEFAULT_CONFIG.copy()


def save_config(config: dict[str, str]) -> None:
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def config_is_valid(config: dict[str, str]) -> tuple[bool, str]:
    ok, msg = validate_save_profiles_path(config.get("save_profiles_path", ""))
    if not ok:
        return False, msg
    ok, msg = validate_game_path(config.get("game_path", ""))
    if not ok:
        return False, msg
    return True, ""


def list_profile_zips() -> list[Path]:
    return sorted(PROFILES_DIR.glob("*.zip"), key=lambda p: p.name.lower())


def path_inside(base: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except Exception:
        return False


def normalize_zip_member_name(member_name: str) -> str:
    """Normalize and validate a zip member path to prevent traversal attacks."""
    raw = member_name.replace("\\", "/").strip()
    normalized = os.path.normpath(raw).replace("\\", "/")

    if normalized in ("", "."):
        return ""
    # Block absolute paths, drive-prefixed paths, and parent traversal.
    if normalized.startswith("/") or normalized.startswith("../") or normalized == "..":
        raise ValueError(f"压缩包中包含非法路径: {member_name}")
    if ":" in normalized.split("/", 1)[0]:
        raise ValueError(f"压缩包中包含非法路径: {member_name}")
    if "/../" in f"/{normalized}/":
        raise ValueError(f"压缩包中包含非法路径: {member_name}")

    return normalized


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> tuple[int, list[str]]:
    file_count = 0
    top_level: set[str] = set()

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            member_name = member.filename.replace("\\", "/")
            if not member_name or member_name.endswith("/"):
                continue

            normalized_member_name = normalize_zip_member_name(member_name)
            if not normalized_member_name:
                continue

            target_path = (dest_dir / normalized_member_name).resolve()
            if not path_inside(dest_dir, target_path):
                raise ValueError(f"压缩包中包含非法路径: {member_name}")

            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src, target_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            file_count += 1

            top = normalized_member_name.split("/", 1)[0]
            if top:
                top_level.add(top)

    return file_count, sorted(top_level)


def get_zip_top_level_dirs(zip_path: Path) -> list[str]:
    top_dirs: set[str] = set()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            member_name = member.filename.replace("\\", "/")
            if not member_name or member_name.endswith("/"):
                continue
            normalized_member_name = normalize_zip_member_name(member_name)
            if not normalized_member_name:
                continue
            top_dirs.add(normalized_member_name.split("/", 1)[0])
    return sorted(top_dirs)


def move_dlc_files(game_root: Path, hidden_root: Path, dlc_patterns: list[str]) -> tuple[int, list[str], list[str]]:
    moved_count = 0
    misses: list[str] = []
    moved_files: list[str] = []
    seen: set[Path] = set()

    game_root = game_root.resolve()
    hidden_root = hidden_root.resolve()
    hidden_root.mkdir(parents=True, exist_ok=True)

    for pattern in dlc_patterns:
        matched = False
        for src in game_root.rglob(pattern):
            src = src.resolve()
            if src in seen or not src.is_file() or not path_inside(game_root, src):
                continue
            rel = src.relative_to(game_root)
            dst = hidden_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                if dst.is_file():
                    dst.unlink()
                else:
                    shutil.rmtree(dst)
            shutil.move(str(src), str(dst))
            seen.add(src)
            moved_count += 1
            moved_files.append(str(rel))
            matched = True

        if not matched:
            misses.append(pattern)

    return moved_count, misses, moved_files


def restore_dlc_files(game_root: Path, hidden_root: Path, dlc_patterns: list[str]) -> tuple[int, list[str], list[str]]:
    restored_count = 0
    misses: list[str] = []
    restored_files: list[str] = []

    game_root = game_root.resolve()
    hidden_root = hidden_root.resolve()
    if not hidden_root.exists() or not hidden_root.is_dir():
        return 0, dlc_patterns[:], []

    for pattern in dlc_patterns:
        matched = False
        for src in hidden_root.rglob(pattern):
            src = src.resolve()
            if not src.is_file() or not path_inside(hidden_root, src):
                continue

            rel = src.relative_to(hidden_root)
            dst = game_root / rel
            if not path_inside(game_root, dst):
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

            restored_count += 1
            restored_files.append(str(rel))
            matched = True

        if not matched:
            misses.append(pattern)

    return restored_count, misses, restored_files


def format_path_multiline(path_text: str, segment_len: int = 56) -> str:
    normalized = path_text.replace("\\", "/")
    if len(normalized) <= segment_len:
        return normalized
    parts = normalized.split("/")
    lines: list[str] = []
    current = ""
    for part in parts:
        candidate = f"{current}/{part}" if current else part
        if len(candidate) > segment_len and current:
            lines.append(current)
            current = part
        else:
            current = candidate
    if current:
        lines.append(current)
    return "\n".join(lines)


class TkTruckArchiver:
    def __init__(self) -> None:
        ensure_bootstrap()
        self.config = load_config()

        self.root = tk.Tk()
        self.lang = self.config.get("language", "zh")
        if self.lang not in TEXTS:
            self.lang = "zh"
        self.root.title(self.t("app_title"))
        self.root.geometry("1100x780")
        self.root.minsize(980, 700)
        self.root.configure(bg=C_BG)
        set_window_icon(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close_request)

        self.status_var = tk.StringVar(value=self.t("ready"))
        self.zip_var = tk.StringVar(value="")
        self.mask_dir_var = tk.StringVar(value=str(APP_DIR / "dlc_hidden"))

        self.save_path_value = None
        self.game_path_value = None
        self.zip_combo = None
        self.log_text = None
        self.install_toggle_btn = None
        self.is_archive_installed = False
        self.installed_profile_dirs: list[Path] = []
        self.boot_messages: list[str] = []
        self.backup_profile_name: str = ""
        self.backup_source_dir: Path | None = None
        self.current_status_key = "ready"
        self.current_status_kwargs: dict[str, object] = {}

    def t(self, key: str, **kwargs: object) -> str:
        text = TEXTS.get(self.lang, TEXTS["zh"]).get(key, TEXTS["zh"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def switch_language(self) -> None:
        self.lang = "en" if self.lang == "zh" else "zh"
        self.config["language"] = self.lang
        save_config(self.config)
        self.root.title(self.t("app_title"))
        self.refresh_status_language()
        self.build_main_ui()
        self.refresh_config_fields()
        self.write_log(self.t("language_switched"))

    def run(self) -> None:
        self.root.withdraw()
        self.show_loading_screen()

        valid, _ = config_is_valid(self.config)
        if not valid:
            ok = self.open_config_dialog(force=True, startup_hidden=True)
            if not ok:
                self.root.destroy()
                return

        self.startup_backup_profile_files()
        self.startup_backup_dlc_files()
        self.build_main_ui()
        self.refresh_config_fields()
        self.refresh_zip_options()

        self.write_log(f"程序目录：{APP_DIR}")
        self.write_log(f"profiles（zip 输入）目录：{PROFILES_DIR}")
        self.write_log(f"配置文件：{CONFIG_FILE}")
        for msg in self.boot_messages:
            self.write_log(msg)
        self.write_log("检测到有效路径配置，已进入接档器。" if self.lang == "zh" else "Valid path configuration detected. Manager is ready.")
        self.set_status_key("ready")

        self.root.deiconify()
        self.root.update_idletasks()
        self.root.mainloop()

    def show_loading_screen(self) -> None:
        splash = tk.Toplevel(self.root)
        set_window_icon(splash)
        splash.overrideredirect(True)
        splash.configure(bg=C_BG)

        w, h = 920, 420
        x = (splash.winfo_screenwidth() - w) // 2
        y = (splash.winfo_screenheight() - h) // 2
        splash.geometry(f"{w}x{h}+{x}+{y}")

        frame = tk.Frame(splash, bg=C_BG_PANEL_DARK, highlightthickness=1, highlightbackground=C_BORDER)
        frame.pack(fill="both", expand=True, padx=16, pady=16)
        
        # Add tech-style top bar
        tk.Frame(frame, bg=C_HIGHLIGHT, height=3).pack(fill="x", padx=1, pady=(1, 0))
        tk.Frame(frame, bg=C_TECH_GREEN, height=1).pack(fill="x", padx=1, pady=(0, 1))

        tk.Label(frame, text=self.t("app_name"), font=("Microsoft YaHei UI", 28, "bold"), fg=C_ACCENT, bg=C_BG_PANEL_DARK).pack(anchor="w", padx=22, pady=(22, 2))
        tk.Label(frame, text=self.t("splash_subtitle"), font=("Microsoft YaHei UI", 11), fg=C_TEXT_MID, bg=C_BG_PANEL_DARK).pack(anchor="w", padx=22)

        status_var = tk.StringVar(value="System boot: initializing...")
        pct_var = tk.StringVar(value="0%")

        tk.Label(frame, textvariable=status_var, font=("Consolas", 13), fg=C_TECH_GREEN, bg=C_BG_PANEL_DARK).pack(anchor="w", padx=22, pady=(26, 8))

        pstyle = ttk.Style(splash)
        pstyle.theme_use("clam")
        pstyle.configure("Cyber.Horizontal.TProgressbar", troughcolor=C_BG_PANEL, background=C_TECH_GREEN, bordercolor=C_BORDER, lightcolor=C_ACCENT, darkcolor=C_ACCENT_SOFT)

        pb = ttk.Progressbar(frame, orient="horizontal", mode="determinate", style="Cyber.Horizontal.TProgressbar", maximum=100)
        pb.pack(fill="x", padx=22, pady=(5, 10))
        tk.Label(frame, textvariable=pct_var, font=("Consolas", 14, "bold"), fg=C_ACCENT, bg=C_BG_PANEL_DARK).pack(anchor="e", padx=22, pady=(8, 0))

        # Add animated status bar
        status_bar = tk.Frame(frame, bg=C_BG_PANEL_DARK, height=20)
        status_bar.pack(fill="x", padx=22, pady=(10, 0))
        status_label = tk.Label(status_bar, text="Initializing system modules...", font=("Consolas", 9), fg=C_TEXT_MID, bg=C_BG_PANEL_DARK)
        status_label.pack(side="left")

        valid, _ = config_is_valid(self.config)
        steps = [
            (12, "System boot: initializing..."),
            (32, "Scanning local profiles package..."),
            (50, "Loading DLC security protocols..."),
            (72, "Reusing local path config..." if valid else "Path config missing, setup required..."),
            (90, "Calibrating neural interface..."),
            (100, "System ready - Awaiting commands"),
        ]

        # Enhanced animation with cyber effects
        spinner = ["|", "/", "-", "\\"]
        spin_idx = 0
        current = 0
        
        # Add pulsing effect to progress bar
        def pulse_effect():
            nonlocal current
            if current <= 100:
                pb["value"] = current
                pct_var.set(f"{current}%")
                
                # Create a pulsing color effect
                intensity = int(255 * (0.7 + 0.3 * abs(current % 100 - 50) / 50))
                pulse_color = f"#{intensity:02x}{min(255, intensity+50):02x}{min(255, intensity+100):02x}"
                pstyle.configure("Cyber.Horizontal.TProgressbar", background=pulse_color)
                
                splash.update_idletasks()
                splash.update()
                time.sleep(0.018)
                
                current += 1
                splash.after(10, pulse_effect)
        
        pulse_effect()
        
        for target, msg in steps:
            while current < target:
                current += 1
                status_var.set(f"{msg}  {spinner[spin_idx % len(spinner)]}")
                status_label.config(text=f"Status: {msg}")
                spin_idx += 1
                pb["value"] = current
                pct_var.set(f"{current}%")
                
                # Pulsing effect
                intensity = int(255 * (0.7 + 0.3 * abs(current % 100 - 50) / 50))
                pulse_color = f"#{intensity:02x}{min(255, intensity+50):02x}{min(255, intensity+100):02x}"
                pstyle.configure("Cyber.Horizontal.TProgressbar", background=pulse_color)
                
                splash.update_idletasks()
                splash.update()
                time.sleep(0.018)

        # Final glow effect
        for i in range(5):
            frame.configure(highlightbackground=C_TECH_GREEN if i % 2 == 0 else C_BORDER)
            splash.update()
            time.sleep(0.1)

        time.sleep(0.3)
        splash.destroy()

    def build_main_ui(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()

        outer = tk.Frame(self.root, bg=C_BG, padx=18, pady=14)
        outer.pack(fill="both", expand=True)

        main = tk.Frame(outer, bg="#0A1B40", highlightthickness=1, highlightbackground=C_BORDER)
        main.pack(fill="both", expand=True)

        # Top tech bars
        tk.Frame(main, bg=C_HIGHLIGHT, height=3).pack(fill="x", padx=1, pady=(1, 0))
        tk.Frame(main, bg=C_ACCENT, height=1).pack(fill="x", padx=1, pady=(0, 1))
        tk.Frame(main, bg=C_TECH_GREEN, height=1).pack(fill="x", padx=1, pady=(0, 2))

        header = tk.Frame(main, bg="#0A1B40")
        header.pack(fill="x", padx=16, pady=(10, 5))
        title_row = tk.Frame(header, bg="#0A1B40")
        title_row.pack(fill="x")
        tk.Label(title_row, text=self.t("app_name"), font=("Microsoft YaHei UI", 32, "bold"), fg=C_ACCENT, bg="#0A1B40").pack(side="left", anchor="w")
        tk.Button(title_row, text=self.t("language_button"), command=self.switch_language,
                 fg=C_TEXT, bg=C_BG_PANEL_DARK, activebackground="#2A57B5", activeforeground=C_TECH_GREEN,
                 bd=1, relief="solid", highlightbackground=C_BORDER, padx=12, pady=5,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side="right", padx=(8, 0))
        tk.Label(header, text=self.t("app_subtitle"), font=("Microsoft YaHei UI", 12), fg=C_TEXT_MID, bg="#0A1B40").pack(anchor="w")
        tk.Label(header, text=self.t("developer_info"), font=("Microsoft YaHei UI", 10), fg=C_TECH_GREEN, bg="#0A1B40").pack(anchor="w", pady=(2, 0))

        # 路径区域: 精简约 30%，只保留游戏路径和存档路径
        config_frame = tk.Frame(main, bg=C_BG_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        config_frame.pack(fill="x", padx=16, pady=(4, 8))

        row_top = tk.Frame(config_frame, bg=C_BG_PANEL)
        row_top.pack(fill="x", padx=12, pady=(8, 6))
        tk.Label(row_top, text=self.t("path_config"), font=("Microsoft YaHei UI", 15, "bold"), fg=C_TEXT, bg=C_BG_PANEL).pack(side="left")
        tk.Button(row_top, text=self.t("edit_paths"), command=lambda: self.open_config_dialog(force=False), 
                 fg=C_TEXT, bg="#1F3A6D", activebackground="#2A57B5", activeforeground=C_TECH_GREEN, 
                 bd=1, relief="solid", highlightbackground=C_BORDER, padx=18, pady=5,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side="right")

        self.save_path_value = tk.Label(
            config_frame,
            text="-",
            fg=C_TEXT,
            bg=C_BG_PANEL,
            anchor="nw",
            justify="left",
            wraplength=0,
            font=("Consolas", 12),
        )
        self.game_path_value = tk.Label(
            config_frame,
            text="-",
            fg=C_TEXT,
            bg=C_BG_PANEL,
            anchor="nw",
            justify="left",
            wraplength=0,
            font=("Consolas", 12),
        )

        row_game = tk.Frame(config_frame, bg=C_BG_PANEL)
        row_game.pack(fill="x", padx=12, pady=(2, 6))
        tk.Label(row_game, text=self.t("game_path"), fg=C_TEXT_MID, bg=C_BG_PANEL, anchor="w", font=("Microsoft YaHei UI", 11)).pack(anchor="w")
        self.game_path_value.pack(anchor="w", fill="x", expand=True, pady=(2, 0))

        row_save = tk.Frame(config_frame, bg=C_BG_PANEL)
        row_save.pack(fill="x", padx=12, pady=(1, 8))
        tk.Label(row_save, text=self.t("save_path"), fg=C_TEXT_MID, bg=C_BG_PANEL, anchor="w", font=("Microsoft YaHei UI", 11)).pack(anchor="w")
        self.save_path_value.pack(anchor="w", fill="x", expand=True, pady=(2, 0))

        action_row = tk.Frame(main, bg="#0A1B40")
        action_row.pack(fill="x", padx=16, pady=(0, 8))

        self.install_toggle_btn = tk.Button(
            action_row,
            text=self.t("install_archive"),
            command=self.on_toggle_install_uninstall,
            fg=C_TEXT,
            bg="#1F3A6D",
            activebackground="#2A57B5",
            activeforeground=C_TECH_GREEN,
            bd=1,
            relief="solid",
            highlightbackground=C_BORDER,
            padx=16,
            pady=8,
            font=("Microsoft YaHei UI", 10, "bold"),
        )
        self.install_toggle_btn.pack(side="left", padx=(0, 8))
        tk.Button(action_row, text=self.t("backup_config"), command=lambda: self.open_config_dialog(force=False), 
                 fg=C_TEXT, bg="#1F3A6D", activebackground="#2A57B5", activeforeground=C_TECH_GREEN, 
                 bd=1, relief="solid", highlightbackground=C_BORDER, padx=16, pady=8,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side="left", padx=(0, 8))
        tk.Button(action_row, text=self.t("clear_log"), command=self.clear_log, 
                 fg=C_TEXT, bg="#1F3A6D", activebackground="#2A57B5", activeforeground=C_TECH_GREEN, 
                 bd=1, relief="solid", highlightbackground=C_BORDER, padx=16, pady=8,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side="left", padx=(0, 8))
        tk.Button(action_row, text=self.t("exit"), command=self.on_close_request, 
                 fg=C_TEXT, bg="#1F3A6D", activebackground="#2A57B5", activeforeground=C_TECH_GREEN, 
                 bd=1, relief="solid", highlightbackground=C_BORDER, padx=16, pady=8,
                 font=("Microsoft YaHei UI", 10, "bold")).pack(side="right")

        status_frame = tk.Frame(main, bg=C_BG_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        status_frame.pack(fill="x", padx=16, pady=(0, 8))
        tk.Frame(status_frame, bg=C_TECH_GREEN, width=5).pack(side="left", fill="y")
        tk.Label(status_frame, text=self.t("status"), fg=C_TEXT_MID, bg=C_BG_PANEL, font=("Microsoft YaHei UI", 11)).pack(side="left", padx=(10, 6), pady=8)
        tk.Label(status_frame, textvariable=self.status_var, fg=C_ACCENT, bg=C_BG_PANEL, font=("Microsoft YaHei UI", 11, "bold")).pack(side="left", pady=8)

        tk.Label(main, text=self.t("hint"), 
                fg=C_TEXT_MID, bg="#0A1B40", font=("Microsoft YaHei UI", 10, "italic")).pack(anchor="w", padx=16, pady=(0, 8))

        logs_frame = tk.Frame(main, bg=C_BG_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        logs_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        tk.Label(logs_frame, text=self.t("logs"), fg=C_ACCENT, bg=C_BG_PANEL, font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w", padx=10, pady=(8, 6))

        log_wrap = tk.Frame(logs_frame, bg=C_BG_PANEL)
        log_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.log_text = tk.Text(log_wrap, height=12, bg="#091635", fg=C_TEXT, insertbackground=C_ACCENT, 
                               relief="solid", bd=1, wrap="word", font=("Consolas", 10),
                               highlightthickness=1, highlightcolor=C_BORDER)
        self.log_text.pack(side="left", fill="both", expand=True)
        ysb = tk.Scrollbar(log_wrap, command=self.log_text.yview, troughcolor=C_BG_PANEL, bg=C_ACCENT)
        ysb.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=ysb.set)

        ysb.config(activebackground=C_TECH_GREEN)

        self.update_install_button_visual()

    def refresh_zip_options(self) -> None:
        zips = list_profile_zips()
        values = [z.name for z in zips]
        if values:
            # 默认选最近修改的 zip
            latest = max(zips, key=lambda p: p.stat().st_mtime)
            self.zip_var.set(latest.name)
        else:
            self.zip_var.set("")

    def choose_zip_targets(self) -> list[Path] | None:
        """Return zip targets to install. None means user canceled."""
        zips = list_profile_zips()
        if not zips:
            return []
        if len(zips) == 1:
            return [zips[0]]

        dlg = tk.Toplevel(self.root)
        set_window_icon(dlg)
        dlg.title(self.t("zip_title"))
        dlg.configure(bg=C_BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)

        w, h = 560, 420
        x = (dlg.winfo_screenwidth() - w) // 2
        y = (dlg.winfo_screenheight() - h) // 2
        dlg.geometry(f"{w}x{h}+{x}+{y}")

        result: dict[str, list[Path] | None] = {"targets": None}

        frame = tk.Frame(dlg, bg=C_BG_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        frame.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(
            frame,
            text=self.t("zip_found", count=len(zips)),
            fg=C_TEXT,
            bg=C_BG_PANEL,
            font=("Microsoft YaHei UI", 13, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(
            frame,
            text=self.t("zip_prompt"),
            fg=C_TEXT_MID,
            bg=C_BG_PANEL,
            font=("Microsoft YaHei UI", 10),
        ).pack(anchor="w", padx=12, pady=(0, 8))

        list_wrap = tk.Frame(frame, bg=C_BG_PANEL)
        list_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        lb = tk.Listbox(
            list_wrap,
            bg=C_BG_PANEL_DARK,
            fg=C_TEXT,
            selectbackground="#2A57B5",
            selectforeground=C_TEXT,
            activestyle="none",
            font=("Consolas", 10),
            relief="solid",
            bd=1,
        )
        for p in zips:
            lb.insert("end", p.name)
        lb.selection_set(0)
        lb.pack(side="left", fill="both", expand=True)

        sb = tk.Scrollbar(list_wrap, command=lb.yview)
        sb.pack(side="right", fill="y")
        lb.configure(yscrollcommand=sb.set)

        btn_row = tk.Frame(frame, bg=C_BG_PANEL)
        btn_row.pack(fill="x", padx=12, pady=(0, 12))

        def pick_one() -> None:
            sel = lb.curselection()
            if not sel:
                messagebox.showwarning(self.t("not_selected_title"), self.t("not_selected_msg"), parent=dlg)
                return
            result["targets"] = [zips[int(sel[0])]]
            dlg.destroy()

        def pick_all() -> None:
            result["targets"] = zips[:]
            dlg.destroy()

        def cancel() -> None:
            result["targets"] = None
            dlg.destroy()

        tk.Button(
            btn_row,
            text=self.t("zip_select"),
            command=pick_one,
            fg=C_TEXT,
            bg="#1F3A6D",
            activebackground="#2A57B5",
            activeforeground=C_TECH_GREEN,
            bd=1,
            relief="solid",
            highlightbackground=C_BORDER,
            padx=14,
            pady=6,
        ).pack(side="left")
        tk.Button(
            btn_row,
            text=self.t("zip_all"),
            command=pick_all,
            fg=C_TEXT,
            bg="#1F3A6D",
            activebackground="#2A57B5",
            activeforeground=C_TECH_GREEN,
            bd=1,
            relief="solid",
            highlightbackground=C_BORDER,
            padx=14,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            btn_row,
            text=self.t("cancel"),
            command=cancel,
            fg=C_TEXT,
            bg=C_BG_PANEL_DARK,
            activebackground=C_BG_PANEL_DARK,
            activeforeground=C_TEXT,
            bd=1,
            relief="solid",
            highlightbackground=C_BORDER,
            padx=14,
            pady=6,
        ).pack(side="right")

        dlg.protocol("WM_DELETE_WINDOW", cancel)
        dlg.grab_set()
        dlg.focus_force()
        self.root.wait_window(dlg)
        return result["targets"]

    def refresh_config_fields(self) -> None:
        save_text = self.config.get("save_profiles_path", "-") or "-"
        game_text = self.config.get("game_path", "-") or "-"
        if self.save_path_value is not None:
            self.save_path_value.config(text=save_text)
        if self.game_path_value is not None:
            self.game_path_value.config(text=game_text)

    def update_install_button_visual(self) -> None:
        if self.install_toggle_btn is None:
            return
        if self.is_archive_installed:
            self.install_toggle_btn.config(
                text=self.t("uninstall_archive"),
                bg=C_DANGER,
                activebackground="#FF6B8B",
                highlightbackground="#FF96B4",
            )
        else:
            self.install_toggle_btn.config(
                text=self.t("install_archive"),
                bg="#1F3A6D",
                activebackground="#2A57B5",
                highlightbackground=C_BORDER,
            )

    def on_toggle_install_uninstall(self) -> None:
        if self.is_archive_installed:
            ok = self.do_uninstall_archive()
            if ok:
                self.is_archive_installed = False
                self.update_install_button_visual()
        else:
            ok = self.do_extract()
            if ok:
                self.is_archive_installed = True
                self.update_install_button_visual()

    def startup_backup_profile_files(self) -> None:
        RPGAPP_DIR.mkdir(parents=True, exist_ok=True)
        RPGAPP_PROFILES_DIR.mkdir(parents=True, exist_ok=True)

        save_root = Path(self.config["save_profiles_path"]).expanduser().resolve()
        if not save_root.exists() or not save_root.is_dir():
            self.boot_messages.append("启动备份失败：存档路径无效。")
            return

        profile_dirs = [p for p in save_root.iterdir() if p.is_dir()]
        if not profile_dirs:
            self.boot_messages.append("启动备份提示：存档路径下未发现存档文件夹。")
            return

        latest_profile = max(profile_dirs, key=lambda p: p.stat().st_mtime)
        backup_dir = RPGAPP_PROFILES_DIR / latest_profile.name
        backup_dir.mkdir(parents=True, exist_ok=True)

        copied = 0
        missed: list[str] = []
        for file_name in BACKUP_FILE_NAMES:
            src = latest_profile / file_name
            dst = backup_dir / file_name
            if src.exists() and src.is_file():
                shutil.copy2(src, dst)
                copied += 1
            else:
                missed.append(file_name)

        self.backup_profile_name = latest_profile.name
        self.backup_source_dir = backup_dir

        self.boot_messages.append(f"启动备份：已锁定最新存档文件夹 -> {latest_profile.name}")
        self.boot_messages.append(f"启动备份：已复制 {copied} 个配置文件到 {backup_dir}")
        if missed:
            self.boot_messages.append(f"启动备份：以下文件未找到 -> {', '.join(missed)}")

    def startup_backup_dlc_files(self) -> None:
        RPGAPP_DIR.mkdir(parents=True, exist_ok=True)
        RPGAPP_DLCS_DIR.mkdir(parents=True, exist_ok=True)

        if not DLC_FILES_TO_HIDE:
            self.boot_messages.append("启动 DLC 备份提示：DLC_FILES_TO_HIDE 为空。")
            return

        game_root = Path(self.config["game_path"]).expanduser().resolve()
        if not game_root.exists() or not game_root.is_dir():
            self.boot_messages.append("启动 DLC 备份失败：游戏路径无效。")
            return

        copied = 0
        misses: list[str] = []
        copied_files: list[str] = []
        seen: set[Path] = set()

        for pattern in DLC_FILES_TO_HIDE:
            matched = False
            for src in game_root.rglob(pattern):
                src = src.resolve()
                if src in seen or not src.is_file() or not path_inside(game_root, src):
                    continue

                rel = src.relative_to(game_root)
                dst = RPGAPP_DLCS_DIR / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

                seen.add(src)
                copied += 1
                copied_files.append(str(rel))
                matched = True

            if not matched:
                misses.append(pattern)

        self.boot_messages.append(f"启动 DLC 备份：已复制 {copied} 个待卸载 DLC 到 {RPGAPP_DLCS_DIR}")
        if copied_files:
            self.boot_messages.append(f"启动 DLC 备份：已备份文件 -> {', '.join(copied_files)}")
        if misses:
            self.boot_messages.append(f"启动 DLC 备份：未匹配到文件 -> {', '.join(misses)}")

    def remove_configured_dlcs_for_install(self) -> tuple[int, list[str], list[str]]:
        if not DLC_FILES_TO_HIDE:
            return 0, [], []

        game_root = Path(self.config["game_path"]).expanduser().resolve()
        if not game_root.exists() or not game_root.is_dir():
            raise ValueError("游戏路径无效，无法处理 DLC。")

        RPGAPP_DIR.mkdir(parents=True, exist_ok=True)
        RPGAPP_DLCS_DIR.mkdir(parents=True, exist_ok=True)
        return move_dlc_files(game_root, RPGAPP_DLCS_DIR, DLC_FILES_TO_HIDE)

    def restore_configured_dlcs_after_uninstall(self) -> tuple[int, list[str], list[str]]:
        if not DLC_FILES_TO_HIDE:
            return 0, [], []

        game_root = Path(self.config["game_path"]).expanduser().resolve()
        if not game_root.exists() or not game_root.is_dir():
            raise ValueError("游戏路径无效，无法还原 DLC。")

        return restore_dlc_files(game_root, RPGAPP_DLCS_DIR, DLC_FILES_TO_HIDE)

    def apply_backup_files_to_profile(self, target_profile_dir: Path) -> tuple[int, list[str]]:
        if self.backup_source_dir is None or not self.backup_source_dir.exists():
            return 0, BACKUP_FILE_NAMES[:]

        copied = 0
        missed: list[str] = []
        for file_name in BACKUP_FILE_NAMES:
            src = self.backup_source_dir / file_name
            dst = target_profile_dir / file_name
            if src.exists() and src.is_file():
                shutil.copy2(src, dst)
                copied += 1
            else:
                missed.append(file_name)
        return copied, missed

    def write_log(self, msg: str) -> None:
        if self.log_text is None:
            return
        # Add timestamp with tech color
        self.log_text.insert("end", f"[{now()}] {msg}\n")
        self.log_text.see("end")
        
        # Color coding for different message types
        line_start = self.log_text.index("end-2c linestart")
        line_end = self.log_text.index("end-1c lineend")
        
        # Different colors based on message content
        if "完成" in msg or "就绪" in msg:
            self.log_text.tag_add("success", line_start, line_end)
            self.log_text.tag_config("success", foreground=C_TECH_GREEN)
        elif "失败" in msg or "错误" in msg or "无效" in msg:
            self.log_text.tag_add("error", line_start, line_end)
            self.log_text.tag_config("error", foreground=C_DANGER)
        elif "DLC" in msg or "屏蔽" in msg:
            self.log_text.tag_add("warning", line_start, line_end)
            self.log_text.tag_config("warning", foreground=C_ACCENT_SOFT)
        else:
            self.log_text.tag_add("info", line_start, line_end)
            self.log_text.tag_config("info", foreground=C_TEXT_MID)

    def clear_log(self) -> None:
        if self.log_text is not None:
            self.log_text.delete("1.0", "end")
        self.write_log("日志已清空。" if self.lang == "zh" else "Log cleared.")

    def set_status(self, msg: str) -> None:
        self.status_var.set(msg)

    def set_status_key(self, key: str, **kwargs: object) -> None:
        self.current_status_key = key
        self.current_status_kwargs = kwargs
        self.status_var.set(self.t(key, **kwargs))

    def refresh_status_language(self) -> None:
        self.status_var.set(self.t(self.current_status_key, **self.current_status_kwargs))

    def on_close_request(self) -> None:
        if self.is_archive_installed:
            self.set_status_key("close_block_status")
            self.write_log(self.t("close_block_log"))
            messagebox.showwarning(self.t("close_block_title"), self.t("close_block_msg"), parent=self.root)
            return
        self.root.destroy()

    def pick_mask_dir(self) -> None:
        with silence_stderr():
            selected = filedialog.askdirectory(parent=self.root, title="选择 DLC 屏蔽目录")
        if selected:
            self.mask_dir_var.set(selected)

    def ensure_valid_config_runtime(self) -> bool:
        ok, msg = config_is_valid(self.config)
        if ok:
            return True
        self.set_status_key("invalid_path_status")
        self.write_log(f"配置无效：{msg}")
        if not self.open_config_dialog(force=True):
            return False
        self.refresh_config_fields()
        self.set_status_key("ready")
        return True

    def do_extract(self) -> bool:
        if not self.ensure_valid_config_runtime():
            return False

        targets = self.choose_zip_targets()
        if targets is None:
            self.set_status_key("install_canceled_status")
            self.write_log(self.t("install_canceled_log"))
            return False
        if not targets:
            self.set_status_key("no_zip_status")
            self.write_log(self.t("no_zip_log"))
            return False

        dest_dir = Path(self.config["save_profiles_path"]).expanduser().resolve()

        try:
            self.set_status_key("extracting_status")
            dest_dir.mkdir(parents=True, exist_ok=True)
            dlc_removed = 0

            try:
                moved, misses, moved_files = self.remove_configured_dlcs_for_install()
                dlc_removed = moved
                self.write_log(f"安装前 DLC 处理：已从游戏目录移除 {moved} 个文件。")
                if moved_files:
                    self.write_log(f"安装前 DLC 处理：已移除文件 -> {', '.join(moved_files)}")
                if misses:
                    self.write_log(f"安装前 DLC 处理：未匹配到文件（可忽略） -> {', '.join(misses)}")
            except Exception as dlc_exc:
                self.set_status_key("extract_failed_status")
                self.write_log(f"安装前 DLC 处理失败：{dlc_exc}")
                return False

            success = 0
            failed = 0
            total_files = 0
            installed_dirs: list[Path] = []
            self.write_log(self.t("install_target_log", count=len(targets)))

            total_targets = len(targets)
            for idx, zip_path in enumerate(targets, start=1):
                self.set_status_key("extracting_progress_status", idx=idx, total=total_targets)
                self.write_log(self.t("install_start_log", idx=idx, total=total_targets, name=zip_path.name))
                if not zip_path.exists():
                    failed += 1
                    self.write_log(self.t("zip_missing_log", path=zip_path))
                    continue

                try:
                    top_dirs = get_zip_top_level_dirs(zip_path)
                    for folder_name in top_dirs:
                        existing = dest_dir / folder_name
                        if existing.exists():
                            if existing.is_dir():
                                shutil.rmtree(existing)
                                self.write_log(self.t("removed_existing_dir_log", path=existing))
                            else:
                                existing.unlink()
                                self.write_log(self.t("removed_existing_file_log", path=existing))

                    count, top_level = safe_extract_zip(zip_path, dest_dir)
                    total_files += count
                    success += 1
                    self.write_log(self.t("extract_done_log", name=zip_path.name, dest=dest_dir, count=count))
                    if top_level:
                        self.write_log(self.t("zip_top_level_log", names=", ".join(top_level)))

                    restore_targets = [dest_dir / p for p in top_level if (dest_dir / p).is_dir()]
                    if not restore_targets and top_dirs:
                        restore_targets = [dest_dir / p for p in top_dirs if (dest_dir / p).is_dir()]

                    for profile_dir in restore_targets:
                        copied, missed = self.apply_backup_files_to_profile(profile_dir)
                        self.write_log(self.t("backup_restore_log", name=profile_dir.name, count=copied))
                        if missed:
                            self.write_log(self.t("backup_restore_missed_log", names=", ".join(missed)))
                        if profile_dir not in installed_dirs:
                            installed_dirs.append(profile_dir)
                    self.write_log(self.t("install_item_done_log", idx=idx, total=total_targets))
                except Exception as one_exc:
                    failed += 1
                    self.write_log(self.t("extract_failed_one_log", name=zip_path.name, reason=one_exc))

            if success > 0 and failed == 0:
                self.installed_profile_dirs = installed_dirs
                self.set_status_key("extract_done_status")
                self.write_log(self.t("install_done_log", success=success, total_files=total_files))
                if self.installed_profile_dirs:
                    names = ", ".join(p.name for p in self.installed_profile_dirs)
                    self.write_log(self.t("installed_recorded_log", names=names))
                return True
            elif success > 0 and failed > 0:
                self.installed_profile_dirs = installed_dirs
                self.set_status_key("partial_done_status")
                self.write_log(self.t("partial_done_log", success=success, failed=failed, total_files=total_files))
                if self.installed_profile_dirs:
                    names = ", ".join(p.name for p in self.installed_profile_dirs)
                    self.write_log(self.t("installed_recorded_log", names=names))
                return True
            else:
                self.set_status_key("extract_failed_status")
                self.write_log(self.t("install_failed_none_log"))
                if dlc_removed > 0:
                    restored, restore_misses, restored_files = self.restore_configured_dlcs_after_uninstall()
                    self.write_log(f"安装失败回滚：已还原 {restored} 个 DLC 文件。")
                    if restored_files:
                        self.write_log(f"安装失败回滚：已还原文件 -> {', '.join(restored_files)}")
                    if restore_misses:
                        self.write_log(f"安装失败回滚：备份中未找到 -> {', '.join(restore_misses)}")
                return False
        except Exception as exc:
            self.set_status_key("extract_failed_status")
            self.write_log(self.t("extract_failed_log", reason=exc))
            if "dlc_removed" in locals() and dlc_removed > 0:
                try:
                    restored, restore_misses, restored_files = self.restore_configured_dlcs_after_uninstall()
                    self.write_log(f"安装异常回滚：已还原 {restored} 个 DLC 文件。")
                    if restored_files:
                        self.write_log(f"安装异常回滚：已还原文件 -> {', '.join(restored_files)}")
                    if restore_misses:
                        self.write_log(f"安装异常回滚：备份中未找到 -> {', '.join(restore_misses)}")
                except Exception as restore_exc:
                    self.write_log(f"安装异常回滚失败：{restore_exc}")
            return False

    def do_uninstall_archive(self) -> bool:
        if not self.ensure_valid_config_runtime():
            return False

        if not self.installed_profile_dirs:
            self.set_status_key("no_uninstall_status")
            self.write_log("卸载取消：没有记录到本次刚安装的存档。")
            return False

        dest_dir = Path(self.config["save_profiles_path"]).expanduser().resolve()

        deleted = 0
        skipped: list[str] = []
        failed: list[str] = []
        remaining: list[Path] = []

        self.set_status_key("uninstalling_status")
        for profile_dir in self.installed_profile_dirs:
            target = profile_dir.expanduser().resolve()
            if not path_inside(dest_dir, target):
                skipped.append(str(profile_dir))
                continue
            if not target.exists():
                skipped.append(target.name)
                continue

            try:
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
                deleted += 1
                self.write_log(f"已卸载本次安装存档：{target.name}")
            except Exception as exc:
                failed.append(f"{target.name} ({exc})")
                remaining.append(target)

        self.installed_profile_dirs = remaining

        if skipped:
            self.write_log(f"卸载跳过：{', '.join(skipped)}")
        has_issue = False
        if failed:
            has_issue = True
            self.write_log(f"卸载部分失败：{', '.join(failed)}")

        try:
            restored, misses, restored_files = self.restore_configured_dlcs_after_uninstall()
            self.write_log(f"卸载后 DLC 还原：已恢复 {restored} 个文件到游戏目录。")
            if restored_files:
                self.write_log(f"卸载后 DLC 还原：已恢复文件 -> {', '.join(restored_files)}")
            if misses:
                self.write_log(f"卸载后 DLC 还原：备份中未找到 -> {', '.join(misses)}")
        except Exception as restore_exc:
            self.write_log(f"卸载后 DLC 还原失败：{restore_exc}")
            has_issue = True

        if has_issue:
            self.set_status_key("uninstall_partial_failed_status")
            return False

        self.set_status_key("uninstall_done_status")
        self.write_log(f"卸载完成：已删除 {deleted} 个本次安装的存档。")
        return True

    def do_hide_dlc(self) -> bool:
        if not self.ensure_valid_config_runtime():
            return False

        mask_dir = self.mask_dir_var.get().strip() or str(APP_DIR / "dlc_hidden")
        self.mask_dir_var.set(mask_dir)
        if not mask_dir:
            self.set_status_key("choose_mask_dir_status")
            self.write_log("请先选择 DLC 屏蔽目录。")
            return False

        if not DLC_FILES_TO_HIDE:
            self.set_status_key("dlc_empty_status")
            self.write_log("DLC_FILES_TO_HIDE 为空，请先在 main.py 配置。")
            return False

        game_root = Path(self.config["game_path"]).expanduser().resolve()
        hidden_root = Path(mask_dir).expanduser().resolve()

        try:
            self.set_status_key("dlc_masking_status")
            moved, misses, moved_files = move_dlc_files(game_root, hidden_root, DLC_FILES_TO_HIDE)
            self.write_log(f"DLC 屏蔽完成：已转移 {moved} 个文件到 {hidden_root}")
            if moved_files:
                self.write_log(f"已转移文件：{', '.join(moved_files)}")
            if misses:
                self.write_log(f"未匹配到文件（可忽略或检查版本）：{', '.join(misses)}")
            self.set_status_key("dlc_mask_done_status")
            return True
        except Exception as exc:
            self.set_status_key("dlc_mask_failed_status")
            self.write_log(f"DLC 屏蔽失败：{exc}")
            return False

    def open_config_dialog(self, force: bool, startup_hidden: bool = False) -> bool:
        dlg = tk.Toplevel(self.root)
        set_window_icon(dlg)
        dlg.title(self.t("config_title_force") if force else self.t("config_title"))
        dlg.configure(bg=C_BG)
        dlg.resizable(False, False)
        if not startup_hidden:
            dlg.transient(self.root)

        w, h = 900, 360
        x = (dlg.winfo_screenwidth() - w) // 2
        y = (dlg.winfo_screenheight() - h) // 2
        dlg.geometry(f"{w}x{h}+{x}+{y}")

        save_var = tk.StringVar(value=self.config.get("save_profiles_path", ""))
        game_var = tk.StringVar(value=self.config.get("game_path", ""))
        err_var = tk.StringVar(value="")
        result = {"ok": False}

        container = tk.Frame(dlg, bg=C_BG_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        container.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(container, text=self.t("config_heading"), fg=C_TEXT, bg=C_BG_PANEL, font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(
            container,
            text=self.t("config_help"),
            justify="left",
            anchor="w",
            fg=C_TEXT_MID,
            bg=C_BG_PANEL,
            font=("Microsoft YaHei UI", 10),
        ).pack(anchor="w", fill="x", padx=12, pady=(0, 8))

        row1 = tk.Frame(container, bg=C_BG_PANEL)
        row1.pack(fill="x", padx=12, pady=6)
        tk.Label(row1, text=self.t("save_path_label"), width=10, fg=C_TEXT_MID, bg=C_BG_PANEL, anchor="w").pack(side="left")
        tk.Entry(row1, textvariable=save_var, fg=C_TEXT, bg=C_BG_PANEL_DARK, insertbackground=C_TEXT, relief="solid", bd=1).pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Button(row1, text=self.t("browse"), command=lambda: self.pick_dir_into_var(save_var, self.t("browse_save_title"), parent=dlg), fg=C_TEXT, bg=C_BG_PANEL_DARK, activebackground=C_BG_PANEL_DARK, activeforeground=C_TEXT, bd=1, relief="solid", highlightbackground=C_BORDER, padx=12).pack(side="left")

        row2 = tk.Frame(container, bg=C_BG_PANEL)
        row2.pack(fill="x", padx=12, pady=6)
        tk.Label(row2, text=self.t("game_path_label"), width=10, fg=C_TEXT_MID, bg=C_BG_PANEL, anchor="w").pack(side="left")
        tk.Entry(row2, textvariable=game_var, fg=C_TEXT, bg=C_BG_PANEL_DARK, insertbackground=C_TEXT, relief="solid", bd=1).pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Button(row2, text=self.t("browse"), command=lambda: self.pick_dir_into_var(game_var, self.t("browse_game_title"), parent=dlg), fg=C_TEXT, bg=C_BG_PANEL_DARK, activebackground=C_BG_PANEL_DARK, activeforeground=C_TEXT, bd=1, relief="solid", highlightbackground=C_BORDER, padx=12).pack(side="left")

        tk.Label(container, textvariable=err_var, fg="#FF8AA1", bg=C_BG_PANEL).pack(anchor="w", padx=12, pady=(4, 0))

        tk.Frame(container, bg=C_BG_PANEL).pack(fill="both", expand=True)
        btn_row = tk.Frame(container, bg=C_BG_PANEL)
        btn_row.pack(fill="x", side="bottom", padx=12, pady=12)

        def on_save() -> None:
            save_val = save_var.get().strip()
            game_val = game_var.get().strip()

            ok, msg = validate_save_profiles_path(save_val)
            if not ok:
                err_var.set(msg)
                messagebox.showwarning(self.t("validation_title"), msg, parent=dlg)
                return

            ok, msg = validate_game_path(game_val)
            if not ok:
                err_var.set(msg)
                messagebox.showwarning(self.t("validation_title"), msg, parent=dlg)
                return

            err_var.set("")
            self.config["save_profiles_path"] = str(Path(save_val).expanduser().resolve())
            self.config["game_path"] = str(Path(game_val).expanduser().resolve())
            save_config(self.config)
            result["ok"] = True
            dlg.destroy()

        def on_close() -> None:
            if force:
                if messagebox.askyesno(self.t("exit"), self.t("exit_config_msg"), parent=dlg):
                    dlg.destroy()
            else:
                dlg.destroy()

        save_btn = tk.Button(
            btn_row,
            text=self.t("save_continue"),
            command=on_save,
            fg=C_TEXT,
            bg=C_BG_PANEL_DARK,
            activebackground=C_BG_PANEL_DARK,
            activeforeground=C_TEXT,
            bd=1,
            relief="solid",
            highlightbackground=C_BORDER,
            padx=14,
            pady=6,
            state="normal",
        )
        save_btn.pack(side="left")
        if not force:
            tk.Button(btn_row, text=self.t("cancel"), command=on_close, fg=C_TEXT, bg=C_BG_PANEL_DARK, activebackground=C_BG_PANEL_DARK, activeforeground=C_TEXT, bd=1, relief="solid", highlightbackground=C_BORDER, padx=14, pady=6).pack(side="left", padx=(8, 0))

        dlg.protocol("WM_DELETE_WINDOW", on_close)
        dlg.grab_set()
        dlg.focus_force()
        self.root.wait_window(dlg)

        if result["ok"]:
            self.refresh_config_fields()
            self.write_log(self.t("config_saved"))
        return result["ok"]

    def pick_dir_into_var(self, var: tk.StringVar, title: str, parent: tk.Misc | None = None) -> None:
        dlg_parent = parent if parent is not None else self.root
        with silence_stderr():
            selected = filedialog.askdirectory(parent=dlg_parent, title=title)
        if selected:
            var.set(selected)


if __name__ == "__main__":
    app = TkTruckArchiver()
    try:
        app.run()
    except KeyboardInterrupt:
        try:
            app.root.destroy()
        except Exception:
            pass
