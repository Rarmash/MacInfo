"""Read-only live-process architecture from Darwin libproc, never from a binary."""
import ctypes
import os
from dataclasses import dataclass

# Apple XNU bsd/sys/proc_info.h: struct proc_archinfo and PROC_PIDARCHINFO.
PROC_PIDARCHINFO = 19
PIDPATH_MAXSIZE = 4096

class ProcArchInfo(ctypes.Structure):
    _fields_ = [("cpu", ctypes.c_int32), ("subtype", ctypes.c_int32)]

@dataclass(frozen=True)
class Probe:
    cpu: int = 0
    status: str = "unavailable"
    errno: int = 0

def load_libproc():
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    lib.proc_pidinfo.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int)
    lib.proc_pidinfo.restype = ctypes.c_int
    lib.proc_pidpath.argtypes = (ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
    lib.proc_pidpath.restype = ctypes.c_int
    return lib

def live_architecture(pid, expected_executable, library=load_libproc):
    """Caller must bracket the probe with observation of the same process birth and path."""
    if type(pid) is not int or not 1 <= pid <= 0x7fffffff:
        return Probe(status="invalid_pid")
    try:
        lib = library()
    except (OSError, AttributeError):
        return Probe(status="libproc_unavailable")

    def executable():
        buffer = ctypes.create_string_buffer(PIDPATH_MAXSIZE)
        ctypes.set_errno(0)
        size = lib.proc_pidpath(pid, buffer, len(buffer))
        if not 0 < size < len(buffer) or not buffer.value:
            return "", ctypes.get_errno()
        value = os.fsdecode(buffer.value)
        return (os.path.realpath(value), 0) if os.path.isabs(value) else ("", 0)

    path, error = executable()
    if not path:
        return Probe(status="pid_path_unavailable", errno=error)
    if path != expected_executable:
        return Probe(status="pid_path_mismatch")
    info = ProcArchInfo()
    ctypes.set_errno(0)
    size = lib.proc_pidinfo(pid, PROC_PIDARCHINFO, 0, ctypes.byref(info), ctypes.sizeof(info))
    error = ctypes.get_errno()
    if size != ctypes.sizeof(info):
        return Probe(status="arch_info_unavailable", errno=error)
    after, error = executable()
    if not after:
        return Probe(status="pid_path_unavailable", errno=error)
    if after != path:
        return Probe(status="pid_path_mismatch")
    if info.cpu <= 0:
        return Probe(status="arch_info_unknown")
    return Probe(info.cpu, "observed")
