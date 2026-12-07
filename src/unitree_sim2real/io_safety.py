"""Fail-closed bounded local I/O, exact-decimal JSON decoding, and numeric guards."""

from __future__ import annotations

import ctypes
import decimal
import errno
import json
import math
import os
import stat
from fractions import Fraction
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAX_INPUT_BYTES = 2 * 1024 * 1024  # 2 MiB hard cap per input file
MAX_JSON_DEPTH = 32
MAX_DECIMAL_TEXT_LEN = 64
MAX_DECIMAL_EXPONENT = 300
MAX_ID_LEN = 128

WINDOWS_RESERVED_DEVICES = frozenset({
    "CON", "CONIN$", "CONOUT$", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(0, 10)),
    *(f"LPT{i}" for i in range(0, 10)),
    "COM\u00b9", "COM\u00b2", "COM\u00b3",
    "LPT\u00b9", "LPT\u00b2", "LPT\u00b3",
})


class InputValidationError(ValueError):
    """Raised when an input file, CLI argument, or structural safety cap is violated."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def is_finite_number(value: Any) -> bool:
    """Return True strictly for finite int/float/Decimal values; reject bool, NaN, Inf, overflow."""
    if isinstance(value, bool):
        return False
    if isinstance(value, decimal.Decimal):
        return value.is_finite() and abs(value.adjusted()) <= MAX_DECIMAL_EXPONENT
    if not isinstance(value, (int, float)):
        return False
    if isinstance(value, int):
        return abs(value) <= 10 ** 300
    return math.isfinite(value)


def require_strict_bool(value: Any, field_name: str) -> bool:
    """Require an exact Python bool (reject 0/1 ints or strings)."""
    if not isinstance(value, bool):
        raise InputValidationError("INVALID_BOOL", f"Field '{field_name}' must be a strict JSON boolean (true/false).")
    return value


def validate_safety_scale(value: Any, name: str = "safety_scale") -> Fraction:
    """Validate an exact rational safety scale strictly within (0, 1] (zero binary-float drift)."""
    if isinstance(value, bool):
        raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite non-Boolean number.")
    if isinstance(value, str):
        raw_s = value.strip()
        if not raw_s or len(raw_s) > MAX_DECIMAL_TEXT_LEN:
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a valid finite decimal in (0, 1.0].")
        try:
            d = decimal.Decimal(raw_s)
        except decimal.InvalidOperation as exc:
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite number in (0, 1.0].") from exc
        if not d.is_finite() or abs(d.adjusted()) > MAX_DECIMAL_EXPONENT:
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite number in (0, 1.0].")
        frac = Fraction(d)
    elif isinstance(value, Fraction):
        frac = value
    elif isinstance(value, decimal.Decimal):
        if not value.is_finite() or abs(value.adjusted()) > MAX_DECIMAL_EXPONENT:
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite number in (0, 1.0].")
        frac = Fraction(value)
    elif isinstance(value, int):
        if abs(value) > 10 ** 300:
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be within (0, 1.0].")
        frac = Fraction(value)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite non-Boolean number.")
        # Use shortest exact decimal representation so 0.90 -> exact Fraction(9, 10)
        frac = Fraction(decimal.Decimal(str(value)))
    else:
        raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be a finite non-Boolean number.")
    if frac <= 0 or frac > 1:
        raise InputValidationError("INVALID_LIMIT", f"Threshold '{name}' must be within (0, 1.0].")
    return frac


def _reject_unsafe_path_syntax(path: Path) -> None:
    raw = str(path)
    norm_slash = raw.replace("\\", "/")
    if (
        raw.startswith("\\\\")
        or raw.startswith("//")
        or norm_slash == "/dev"
        or norm_slash.startswith("/dev/")
        or (len(path.parts) >= 2 and path.parts[0] in ("/", "\\") and path.parts[1] == "dev")
    ):
        raise InputValidationError(
            "UNSAFE_PATH_REJECTED",
            "Network (UNC) and device paths are rejected under the local-only policy.",
        )
    if os.name == "nt":
        for idx, part in enumerate(path.parts):
            # Allow only an actual drive/anchor root ("C:" or "C:\\" / "C:/") at index 0
            is_drive_root = (
                idx == 0
                and len(part) >= 2
                and part[0].isalpha()
                and part[1] == ":"
                and (
                    (len(part) == 2 and part == path.drive)
                    or (len(part) == 3 and part[2] in ("\\", "/") and part == path.anchor)
                )
            )
            if is_drive_root:
                continue
            if ":" in part:
                raise InputValidationError(
                    "UNSAFE_PATH_REJECTED",
                    "Colon-suffixed device names and alternate data streams are rejected on Windows.",
                )
            stem = part.rstrip(" .:").split(":", 1)[0].split(".", 1)[0].rstrip(" ").upper()
            if stem in WINDOWS_RESERVED_DEVICES:
                raise InputValidationError(
                    "UNSAFE_PATH_REJECTED",
                    "Windows reserved device names are rejected under the local-only policy.",
                )


def _reject_windows_remote_drive(abs_path: Path) -> None:
    """Reject mapped network drives (DRIVE_REMOTE=4) or invalid roots before any lstat/open on Windows."""
    drive = abs_path.drive
    if not drive:
        raise InputValidationError("UNSAFE_PATH_REJECTED", "Missing local drive letter on Windows path.")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_drive_type = kernel32.GetDriveTypeW
    get_drive_type.argtypes = [ctypes.c_wchar_p]
    get_drive_type.restype = ctypes.c_uint32
    dtype = get_drive_type(drive + "\\")
    # 0=DRIVE_UNKNOWN, 1=DRIVE_NO_ROOT_DIR, 4=DRIVE_REMOTE (network share)
    if dtype in (0, 1, 4):
        raise InputValidationError(
            "UNSAFE_PATH_REJECTED",
            "Mapped network drives and non-local drive roots are rejected under the local-only policy.",
        )


def _reject_symlink_chain_windows_topdown(abs_path: Path) -> None:
    """Walk path components TOP-DOWN from drive root to leaf on Windows, rejecting symlinks/reparse points before descending."""
    _reject_windows_remote_drive(abs_path)
    parts = abs_path.parts
    if not parts:
        return
    cur = Path(parts[0])
    for part in parts[1:]:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            break
        except OSError as exc:
            raise InputValidationError("FILE_READ_ERROR", f"Unable to inspect path: {abs_path.name}") from exc
        if stat.S_ISLNK(st.st_mode):
            raise InputValidationError("SYMLINK_REJECTED", f"Symbolic links are rejected: {abs_path.name}")
        reparse_attr = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if reparse_attr and (getattr(st, "st_file_attributes", 0) & reparse_attr):
            raise InputValidationError("SYMLINK_REJECTED", f"Reparse points/symlinks are rejected: {abs_path.name}")


def _windows_final_path_from_winhandle(handle: int) -> Path:
    """Resolve the exact kernel final DOS path from a raw Windows HANDLE (preserving disk casing)."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_final = kernel32.GetFinalPathNameByHandleW
    get_final.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
    get_final.restype = ctypes.c_uint32

    buf_len = get_final(ctypes.c_void_p(handle), None, 0, 0)
    if buf_len == 0:
        raise InputValidationError("FILE_READ_ERROR", "Unable to resolve final path for opened handle.")
    buf = ctypes.create_unicode_buffer(buf_len + 1)
    written = get_final(ctypes.c_void_p(handle), buf, buf_len + 1, 0)
    if written == 0 or written > buf_len:
        raise InputValidationError("FILE_READ_ERROR", "Failed to query final path for opened handle.")
    final_raw = buf.value
    upper_raw = final_raw.upper()
    if upper_raw.startswith("\\\\?\\UNC\\") or upper_raw.startswith("\\\\.\\"):
        raise InputValidationError("UNSAFE_PATH_REJECTED", "Opened handle resolved to a network (UNC) or device path.")
    if final_raw.startswith("\\\\?\\"):
        final_raw = final_raw[4:]
    final_path = Path(final_raw)
    _reject_windows_remote_drive(final_path)
    return final_path


def _windows_final_path_by_handle(fd: int) -> Path:
    """Resolve the kernel final DOS path directly from an open Windows file descriptor."""
    import msvcrt

    return _windows_final_path_from_winhandle(msvcrt.get_osfhandle(fd))


class _BY_HANDLE_FILE_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("dwFileAttributes", ctypes.c_uint32),
        ("ftCreationTimeLow", ctypes.c_uint32),
        ("ftCreationTimeHigh", ctypes.c_uint32),
        ("ftLastAccessTimeLow", ctypes.c_uint32),
        ("ftLastAccessTimeHigh", ctypes.c_uint32),
        ("ftLastWriteTimeLow", ctypes.c_uint32),
        ("ftLastWriteTimeHigh", ctypes.c_uint32),
        ("dwVolumeSerialNumber", ctypes.c_uint32),
        ("nFileSizeHigh", ctypes.c_uint32),
        ("nFileSizeLow", ctypes.c_uint32),
        ("nNumberOfLinks", ctypes.c_uint32),
        ("nFileIndexHigh", ctypes.c_uint32),
        ("nFileIndexLow", ctypes.c_uint32),
    ]


def _windows_handle_info(handle: int) -> Tuple[int, Tuple[int, int, int]]:
    """Query (dwFileAttributes, (volume_serial, index_high, index_low)) from an open Windows HANDLE."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_info = kernel32.GetFileInformationByHandle
    get_info.argtypes = [ctypes.c_void_p, ctypes.POINTER(_BY_HANDLE_FILE_INFORMATION)]
    get_info.restype = ctypes.c_int
    info = _BY_HANDLE_FILE_INFORMATION()
    if not get_info(ctypes.c_void_p(handle), ctypes.byref(info)):
        raise InputValidationError("FILE_READ_ERROR", "Unable to query Windows handle file identity.")
    return info.dwFileAttributes, (info.dwVolumeSerialNumber, info.nFileIndexHigh, info.nFileIndexLow)


def _windows_open_handle_no_reparse(abs_path: Path, is_dir: bool) -> int:
    """Open a Windows file or directory handle with FILE_FLAG_OPEN_REPARSE_POINT and reject reparse points on the opened handle."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_file = kernel32.CreateFileW
    create_file.argtypes = [
        ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
        ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
    ]
    create_file.restype = ctypes.c_void_p
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [ctypes.c_void_p]
    close_handle.restype = ctypes.c_int

    invalid_handle = ctypes.c_void_p(-1).value
    # GENERIC_READ=0x80000000 for file, 0 (metadata-only) for dir; FILE_SHARE_READ|WRITE|DELETE=7; OPEN_EXISTING=3
    # FILE_FLAG_OPEN_REPARSE_POINT=0x00200000, FILE_FLAG_BACKUP_SEMANTICS=0x02000000
    access = 0 if is_dir else 0x80000000
    flags = 0x00200000 | (0x02000000 if is_dir else 0)
    h = create_file(str(abs_path), access, 7, None, 3, flags, None)
    if h is None or h == invalid_handle:
        err_no = ctypes.get_last_error()
        if err_no in (2, 3):  # ERROR_FILE_NOT_FOUND, ERROR_PATH_NOT_FOUND
            raise InputValidationError(
                "DIR_NOT_FOUND" if is_dir else "FILE_NOT_FOUND",
                f"{'Directory' if is_dir else 'Input file'} not found: {abs_path.name}",
            )
        raise InputValidationError("FILE_READ_ERROR", f"Unable to open local handle: {abs_path.name}")

    try:
        attrs, _ = _windows_handle_info(h)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
        dir_flag = 0x0010  # FILE_ATTRIBUTE_DIRECTORY
        if attrs & reparse_flag:
            raise InputValidationError("SYMLINK_REJECTED", f"Reparse points/symlinks are rejected: {abs_path.name}")
        if is_dir and not (attrs & dir_flag):
            raise InputValidationError("NOT_A_DIRECTORY", f"Path is not a regular local directory: {abs_path.name}")
        if not is_dir and (attrs & dir_flag):
            raise InputValidationError("NOT_A_FILE", f"Input path is not a regular file: {abs_path.name}")
        return int(h)
    except BaseException:
        close_handle(ctypes.c_void_p(h))
        raise


def _windows_close_handle(handle: int) -> None:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [ctypes.c_void_p]
    close_handle.restype = ctypes.c_int
    close_handle(ctypes.c_void_p(handle))


def _windows_final_dir_path(abs_dir: Path) -> Path:
    """Resolve canonical disk-cased final path of an approved local Windows directory via no-reparse handle."""
    h = _windows_open_handle_no_reparse(abs_dir, is_dir=True)
    try:
        return _windows_final_path_from_winhandle(h)
    finally:
        _windows_close_handle(h)


def _windows_verify_ancestor_identity(final_file_path: Path, root_final_path: Path, root_file_id: Tuple[int, int, int]) -> None:
    """Verify both case-sensitive path prefix AND exact kernel (vol_serial, file_index) identity against still-open root handle."""
    if not _is_strict_subpath_case_sensitive(final_file_path, root_final_path):
        raise InputValidationError("PATH_OUTSIDE_ROOT", f"Opened handle escapes workspace root: {final_file_path.name}")
    # Open the root_final_path ancestor prefix with no-reparse handle and confirm identical kernel file index to held root handle
    h_anc = _windows_open_handle_no_reparse(root_final_path, is_dir=True)
    try:
        _, anc_id = _windows_handle_info(h_anc)
        if anc_id != root_file_id:
            raise InputValidationError("PATH_OUTSIDE_ROOT", f"Workspace root identity changed during open: {final_file_path.name}")
    finally:
        _windows_close_handle(h_anc)


def _is_strict_subpath_case_sensitive(child: Path, root: Path) -> bool:
    """Case-sensitive component prefix check (safe on both standard and case-sensitive Windows volumes)."""
    c_parts = child.parts
    r_parts = root.parts
    return len(c_parts) > len(r_parts) and c_parts[:len(r_parts)] == r_parts


def _open_dir_no_symlinks_posix(abs_dir: Path) -> int:
    """POSIX kernel-enforced step-by-step openat directory walk from '/' with O_DIRECTORY | O_NOFOLLOW | O_NONBLOCK."""
    if not (
        hasattr(os, "O_DIRECTORY")
        and hasattr(os, "O_NOFOLLOW")
        and hasattr(os, "O_NONBLOCK")
        and (os.open in getattr(os, "supports_dir_fd", ()))
    ):
        raise InputValidationError(
            "UNSUPPORTED_CONTAINMENT",
            "POSIX safe directory checks require O_NOFOLLOW, O_DIRECTORY, O_NONBLOCK, and dir_fd support.",
        )
    anchor = abs_dir.anchor or "/"
    parts = abs_dir.parts[1:]
    if any(p in ("", ".", "..") for p in parts) or (anchor == "/" and len(parts) >= 1 and parts[0] == "dev"):
        raise InputValidationError("UNSAFE_PATH_REJECTED", f"Invalid or device POSIX path: {abs_dir.name}")
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK
    cur_fd = os.open(anchor, dir_flags)
    try:
        for part in parts:
            next_fd = os.open(part, dir_flags, dir_fd=cur_fd)
            os.close(cur_fd)
            cur_fd = next_fd
        return cur_fd
    except BaseException:
        try:
            os.close(cur_fd)
        except OSError:
            pass
        raise


def _open_relative_from_dirfd_posix(base_dir_fd: int, rel_parts: Tuple[str, ...], open_flags: int) -> int:
    """Walk relative path components from an ALREADY-OPEN root directory fd with O_NOFOLLOW | O_NONBLOCK (zero root race)."""
    if not rel_parts or any(p in ("", ".", "..") for p in rel_parts):
        raise InputValidationError("PATH_OUTSIDE_ROOT", "Invalid relative path under root directory.")
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK
    cur_fd = base_dir_fd
    owns_cur = False
    try:
        for part in rel_parts[:-1]:
            next_fd = os.open(part, dir_flags, dir_fd=cur_fd)
            if owns_cur:
                os.close(cur_fd)
            cur_fd = next_fd
            owns_cur = True
        return os.open(rel_parts[-1], open_flags, dir_fd=cur_fd)
    finally:
        if owns_cur:
            try:
                os.close(cur_fd)
            except OSError:
                pass


def _open_path_no_symlinks_posix(abs_target: Path, open_flags: int) -> int:
    """POSIX kernel-enforced step-by-step openat walk from '/' to leaf with O_NOFOLLOW | O_NONBLOCK on every component."""
    if not (
        hasattr(os, "O_DIRECTORY")
        and hasattr(os, "O_NOFOLLOW")
        and hasattr(os, "O_NONBLOCK")
        and (os.open in getattr(os, "supports_dir_fd", ()))
    ):
        raise InputValidationError(
            "UNSUPPORTED_CONTAINMENT",
            "POSIX safe file opens require O_NOFOLLOW, O_DIRECTORY, O_NONBLOCK, and dir_fd support.",
        )
    anchor = abs_target.anchor or "/"
    parts = abs_target.parts[1:]
    if not parts or any(p in ("", ".", "..") for p in parts) or (anchor == "/" and parts[0] == "dev"):
        raise InputValidationError("UNSAFE_PATH_REJECTED", f"Invalid or device POSIX path: {abs_target.name}")
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK
    cur_fd = os.open(anchor, dir_flags)
    try:
        for part in parts[:-1]:
            next_fd = os.open(part, dir_flags, dir_fd=cur_fd)
            os.close(cur_fd)
            cur_fd = next_fd
        return os.open(parts[-1], open_flags, dir_fd=cur_fd)
    finally:
        try:
            os.close(cur_fd)
        except OSError:
            pass


def validate_local_directory(path: Path) -> Path:
    """Validate that a caller-supplied directory is strictly local (no UNC/remote-drive/device/symlink)."""
    _reject_unsafe_path_syntax(path)
    abs_path = Path(os.path.abspath(str(path)))
    _reject_unsafe_path_syntax(abs_path)
    if os.name == "nt":
        _reject_symlink_chain_windows_topdown(abs_path)
        try:
            st = os.lstat(abs_path)
        except FileNotFoundError as exc:
            raise InputValidationError("DIR_NOT_FOUND", f"Directory not found: {path.name}") from exc
        except OSError as exc:
            raise InputValidationError("FILE_READ_ERROR", f"Unable to inspect directory: {path.name}") from exc
        if not stat.S_ISDIR(st.st_mode):
            raise InputValidationError("NOT_A_DIRECTORY", f"Path is not a regular local directory: {path.name}")
        return _windows_final_dir_path(abs_path)

    dir_fd: Optional[int] = None
    try:
        dir_fd = _open_dir_no_symlinks_posix(abs_path)
        st = os.fstat(dir_fd)
        if not stat.S_ISDIR(st.st_mode):
            raise InputValidationError("NOT_A_DIRECTORY", f"Path is not a regular local directory: {path.name}")
        return abs_path
    except InputValidationError:
        raise
    except FileNotFoundError as exc:
        raise InputValidationError("DIR_NOT_FOUND", f"Directory not found: {path.name}") from exc
    except NotADirectoryError as exc:
        raise InputValidationError("NOT_A_DIRECTORY", f"Path is not a regular local directory: {path.name}") from exc
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise InputValidationError("SYMLINK_REJECTED", f"Symbolic links are rejected: {path.name}") from exc
        if exc.errno == errno.ENOTDIR:
            raise InputValidationError("NOT_A_DIRECTORY", f"Path is not a regular local directory: {path.name}") from exc
        raise InputValidationError("FILE_READ_ERROR", f"Unable to inspect directory: {path.name}") from exc
    finally:
        if dir_fd is not None:
            try:
                os.close(dir_fd)
            except OSError:
                pass


def read_text_bounded(
    path: Path,
    max_bytes: int = MAX_INPUT_BYTES,
    root_dir: Optional[Path] = None,
) -> str:
    """Open one approved local regular file non-blockingly with handle/dir_fd containment and <= max_bytes+1 cap."""
    _reject_unsafe_path_syntax(path)
    abs_target = Path(os.path.abspath(str(path)))
    _reject_unsafe_path_syntax(abs_target)

    abs_root: Optional[Path] = None
    if root_dir is not None:
        _reject_unsafe_path_syntax(root_dir)
        abs_root = Path(os.path.abspath(str(root_dir)))
        _reject_unsafe_path_syntax(abs_root)

    resolved_root: Optional[Path] = None
    win_root_handle: Optional[int] = None
    win_root_file_id: Optional[Tuple[int, int, int]] = None
    posix_rel_parts: Optional[Tuple[str, ...]] = None
    posix_root_fd: Optional[int] = None

    if os.name == "nt":
        _reject_symlink_chain_windows_topdown(abs_target)
        if abs_root is not None:
            _reject_symlink_chain_windows_topdown(abs_root)
            # Keep root handle OPEN across file open so its kernel file index cannot be replaced/recycled
            win_root_handle = _windows_open_handle_no_reparse(abs_root, is_dir=True)
            try:
                _, win_root_file_id = _windows_handle_info(win_root_handle)
                resolved_root = _windows_final_path_from_winhandle(win_root_handle)
            except BaseException:
                _windows_close_handle(win_root_handle)
                win_root_handle = None
                raise
        open_flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    else:
        if not (
            hasattr(os, "O_NOFOLLOW")
            and hasattr(os, "O_DIRECTORY")
            and hasattr(os, "O_NONBLOCK")
            and (os.open in getattr(os, "supports_dir_fd", ()))
        ):
            raise InputValidationError(
                "UNSUPPORTED_CONTAINMENT",
                "POSIX safe file opens require O_NOFOLLOW, O_DIRECTORY, O_NONBLOCK, and dir_fd support.",
            )
        if abs_root is not None and root_dir is not None:
            try:
                rel_path = abs_target.relative_to(abs_root)
            except ValueError as exc:
                raise InputValidationError("PATH_OUTSIDE_ROOT", f"Input path escapes workspace root: {path.name}") from exc
            if not rel_path.parts or any(p in ("", ".", "..") for p in rel_path.parts):
                raise InputValidationError("PATH_OUTSIDE_ROOT", f"Invalid relative target under root: {path.name}")
            posix_rel_parts = rel_path.parts
            try:
                posix_root_fd = _open_dir_no_symlinks_posix(abs_root)
            except InputValidationError:
                raise
            except FileNotFoundError as exc:
                raise InputValidationError("DIR_NOT_FOUND", f"Workspace root not found: {root_dir.name}") from exc
            except OSError as exc:
                if exc.errno == errno.ELOOP:
                    raise InputValidationError("SYMLINK_REJECTED", f"Symbolic links are rejected: {root_dir.name}") from exc
                raise InputValidationError("FILE_READ_ERROR", f"Unable to open workspace root: {root_dir.name}") from exc
        open_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK

    fd: Optional[int] = None
    try:
        if os.name == "nt":
            import msvcrt

            h_file = _windows_open_handle_no_reparse(abs_target, is_dir=False)
            try:
                final_handle_path = _windows_final_path_from_winhandle(h_file)
                if resolved_root is not None and win_root_file_id is not None:
                    _windows_verify_ancestor_identity(final_handle_path, resolved_root, win_root_file_id)
                fd = msvcrt.open_osfhandle(h_file, open_flags)
            except BaseException:
                if fd is None:
                    _windows_close_handle(h_file)
                raise
        elif posix_root_fd is not None and posix_rel_parts is not None:
            # Walk directly from the STILL-OPEN root directory descriptor (zero root replacement TOCTOU)
            fd = _open_relative_from_dirfd_posix(posix_root_fd, posix_rel_parts, open_flags)
        else:
            fd = _open_path_no_symlinks_posix(abs_target, open_flags)

        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise InputValidationError("NOT_A_FILE", f"Input path is not a regular file: {path.name}")

        chunks: List[bytes] = []
        total = 0
        limit_plus_one = max_bytes + 1
        while total < limit_plus_one:
            chunk = os.read(fd, min(65536, limit_plus_one - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > max_bytes:
            raise InputValidationError("FILE_TOO_LARGE", f"Input file exceeds {max_bytes} byte safety limit.")
        raw = b"".join(chunks)
    except InputValidationError:
        raise
    except FileNotFoundError as exc:
        raise InputValidationError("FILE_NOT_FOUND", f"Input file not found: {path.name}") from exc
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise InputValidationError("SYMLINK_REJECTED", f"Symbolic links are rejected: {path.name}") from exc
        raise InputValidationError("FILE_READ_ERROR", f"Failed to read input file ({exc.__class__.__name__}): {path.name}") from exc
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if win_root_handle is not None:
            try:
                _windows_close_handle(win_root_handle)
            except OSError:
                pass
        if posix_root_fd is not None:
            try:
                os.close(posix_root_fd)
            except OSError:
                pass

    if b"\x00" in raw:
        raise InputValidationError("BINARY_INPUT_REJECTED", "Binary NUL byte detected in text input.")
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise InputValidationError("INVALID_UTF8", f"Input file is not valid UTF-8: {path.name}") from exc


def _reject_json_constant(token: str) -> Any:
    raise InputValidationError("NONSTANDARD_JSON_CONSTANT", f"Nonstandard JSON constant rejected: {token}")


def _parse_exact_int(token: str) -> int:
    if len(token) > MAX_DECIMAL_TEXT_LEN:
        raise InputValidationError("NON_FINITE_NUMBER", "JSON integer literal exceeds 64-character safety cap.")
    return int(token)


def _parse_exact_decimal(token: str) -> decimal.Decimal:
    if len(token) > MAX_DECIMAL_TEXT_LEN:
        raise InputValidationError("NON_FINITE_NUMBER", "JSON numeric literal exceeds 64-character precision cap.")
    try:
        d = decimal.Decimal(token)
    except decimal.InvalidOperation as exc:
        raise InputValidationError("NON_FINITE_NUMBER", "Invalid decimal literal in JSON.") from exc
    if not d.is_finite() or abs(d.adjusted()) > MAX_DECIMAL_EXPONENT:
        raise InputValidationError("NON_FINITE_NUMBER", "JSON decimal literal out of finite safety bounds.")
    return d


def _no_duplicate_keys_hook(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for k, v in pairs:
        try:
            k.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise InputValidationError("INVALID_UNICODE_SURROGATE", "JSON key contains lone UTF-16 surrogate.") from exc
        if k in out:
            raise InputValidationError("DUPLICATE_JSON_KEY", "Duplicate JSON key rejected.")
        out[k] = v
    return out


def _check_json_tree(obj: Any, depth: int = 0) -> None:
    if depth > MAX_JSON_DEPTH:
        raise InputValidationError("JSON_DEPTH_EXCEEDED", f"JSON nesting exceeds {MAX_JSON_DEPTH} levels.")
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                try:
                    k.encode("utf-8", errors="strict")
                except UnicodeEncodeError as exc:
                    raise InputValidationError("INVALID_UNICODE_SURROGATE", "JSON key contains lone UTF-16 surrogate.") from exc
            _check_json_tree(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            _check_json_tree(v, depth + 1)
    elif isinstance(obj, str):
        try:
            obj.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise InputValidationError("INVALID_UNICODE_SURROGATE", "JSON string contains lone UTF-16 surrogate.") from exc
    elif isinstance(obj, (int, float, decimal.Decimal)) and not isinstance(obj, bool):
        if not is_finite_number(obj):
            raise InputValidationError("NON_FINITE_NUMBER", "JSON contains non-finite or overflowing numeric literal.")


def load_json_exact(
    path: Path,
    max_bytes: int = MAX_INPUT_BYTES,
    root_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load a UTF-8 JSON object with bounded parse_int/parse_float, rejecting dup keys, surrogates, NaN/Inf, deep nesting."""
    text = read_text_bounded(path, max_bytes=max_bytes, root_dir=root_dir)
    try:
        data = json.loads(
            text,
            parse_int=_parse_exact_int,
            parse_float=_parse_exact_decimal,
            parse_constant=_reject_json_constant,
            object_pairs_hook=_no_duplicate_keys_hook,
        )
    except InputValidationError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise InputValidationError("INVALID_JSON", f"Malformed or unsafe JSON in {path.name}.") from exc
    if not isinstance(data, dict):
        raise InputValidationError("JSON_ROOT_NOT_OBJECT", "JSON root must be an object.")
    _check_json_tree(data, 0)
    return data
