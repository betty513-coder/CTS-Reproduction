"""Archive the baseline plus v2 reports, scripts and raw text for offline reanalysis."""
import os
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
os.chdir(Path(__file__).resolve().parents[1])
v=Path('v2')
pdf=v/'paper'
src=['manuscript.tex','IEEEtran.cls','paths.pdf','trajectory.pdf','impact.pdf','build.sh']
with ZipFile(pdf/'ISEDA2027-timing-source.zip','w',ZIP_DEFLATED) as arc:
    for name in src:arc.write(pdf/name,name)
lst=Path('checksums.sha256')
files={Path(z.split('  ',1)[1]) for z in lst.read_text().splitlines()}|{lst}
files.update(p for p in v.iterdir() if p.is_file() and p.suffix not in {'.zip','.sha256'})
files.update(v.glob('tables/*.csv'))
files.update(v.glob('selected/*/*/edit.tcl'))
files.update(pdf/a for a in src+['manuscript.pdf','study.tex'])
for p in Path('runs').glob('*/*'):
    if p.name not in ['guard','pair','stop','normal','useful','prefix','fullrc','repeat']:continue
    files.update(q for q in p.iterdir() if q.is_file() and q.suffix not in ('.odb','.def','.spef','.gz'))
sums=v/'checksums.sha256'
sums.write_text(''.join(f'{sha256(f.read_bytes()).hexdigest()}  {f}\n' for f in sorted(files)))
with ZipFile(v/'CTS27-timing-study.zip','w',ZIP_DEFLATED,compresslevel=5) as arc:
    for f in sorted(files|{sums}):arc.write(f,Path('cts27')/f)
print('Archived',len(files),'files plus checksums.')
