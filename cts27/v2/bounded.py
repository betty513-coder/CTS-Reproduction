"""Run an optional solver job with an RSS limit on its process group."""
import os,time,sys,signal,subprocess
from pathlib import Path
p=subprocess.Popen(sys.argv[1:],start_new_session=True)
start=time.monotonic()
peak=0
while p.poll() is None:
    rss=0
    for file in Path('/proc').glob('[0-9]*/stat'):
        try:
            z=file.read_text().rsplit(')',1)[1].split()
            if int(z[2])==p.pid:rss+=int(z[21])*os.sysconf('SC_PAGE_SIZE')
        except (FileNotFoundError,ProcessLookupError,PermissionError):
            continue
    peak=max(peak,rss)
    free_kb=int(next(r for r in Path('/proc/meminfo').read_text().splitlines() if r.startswith('MemAvailable:')).split()[1])
    if rss>8192*(1024**2) or free_kb<4194304 or time.monotonic()-start>360:
        print("Optional solver reached resource bound",peak//1024**2,flush=True)
        if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
        p.wait()
        sys.exit(124)
    time.sleep(.4)
print('peak RSS (MiB)',peak//1024**2)
sys.exit(p.returncode)
