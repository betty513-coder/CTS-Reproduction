"""Bundle the reanalysis inputs and scripts, leaving large binary checkpoints local."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZIP_DEFLATED
import os
os.chdir(Path(__file__).resolve().parent)
files=[p for p in Path().iterdir() if p.is_file() and p.name!='checksums.sha256' and p.suffix!='.zip']
files+=list(Path('tables').glob('*.csv'))
files+=[p for p in Path('inputs').rglob('*') if p.is_file() and p.suffix not in ('.def','.sdc')]
src=[Path('paper/manuscript.tex'),*sorted(Path('paper').glob('figure[123].pdf'))]
with ZipFile('paper/ISEDA2027-source.zip','w',ZIP_DEFLATED) as f:
    for p in src:f.write(p,p.name)
files+=src+[Path('paper/manuscript.pdf'),Path('paper/build.py')]
for p in Path('runs').rglob('*'):
    if not p.is_file() or p.suffix in ('.odb','.spef','.gz'):continue
    if len(p.parts)>3 and p.parts[2] in ('global','place','joint') and p.parts[1]!='s38584':continue
    if p.suffix in ('.buf1','.buf2','.orig','.sense','.control','.weak','.weakest','.fast') and p.parts[1]!='s38584':continue
    files.append(p)
files.sort()
checks=Path('checksums.sha256')
checks.write_text(''.join(f'{sha256(p.read_bytes()).hexdigest()}  {p}\n' for p in files))
with ZipFile('CTS27-research.zip','w',ZIP_DEFLATED,compresslevel=5) as f:
    for p in files+[checks]: f.write(p,Path('cts27')/p)
print(len(files),'files plus checksums')
