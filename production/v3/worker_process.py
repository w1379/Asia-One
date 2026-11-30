import os
import subprocess


class OwnedProcess:
    """Tie the child to this Windows supervisor, including abrupt controller exits."""
    def __init__(self,command,root,log,capture=False):
        self.job=None
        self.proc=subprocess.Popen(command,cwd=root,stdout=subprocess.PIPE if capture else log,stderr=log,stdin=subprocess.DEVNULL,text=capture)
        if os.name!='nt':return
        import ctypes as ct
        from ctypes import wintypes as wt
        class Basic(ct.Structure):
            _fields_=[('process_time',ct.c_int64),('job_time',ct.c_int64),('flags',wt.DWORD),('min_ws',ct.c_size_t),('max_ws',ct.c_size_t),('active',wt.DWORD),('affinity',ct.c_size_t),('priority',wt.DWORD),('scheduling',wt.DWORD)]
        class Extended(ct.Structure):
            _fields_=[('basic',Basic),('io',ct.c_uint64*6),('memory',ct.c_size_t*4)]
        self.kernel=ct.WinDLL('kernel32',use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes=[ct.c_void_p,wt.LPCWSTR];self.kernel.CreateJobObjectW.restype=wt.HANDLE
        self.kernel.SetInformationJobObject.argtypes=[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes=[wt.HANDLE,wt.HANDLE]
        self.kernel.CloseHandle.argtypes=[wt.HANDLE]
        self.job=self.kernel.CreateJobObjectW(None,None)
        info=Extended();info.basic.flags=0x2000
        if not self.job or not self.kernel.SetInformationJobObject(self.job,9,ct.byref(info),ct.sizeof(info)) or not self.kernel.AssignProcessToJobObject(self.job,int(self.proc._handle)):
            err=ct.get_last_error();self.close();raise OSError(err,'Unable to bind independent worker lifetime')

    def close(self):
        if self.proc.poll() is None:self.proc.kill()
        self.proc.wait()
        if self.job:self.kernel.CloseHandle(self.job);self.job=None

    def __enter__(self):
        return self.proc

    def __exit__(self,*exc):
        self.close()
