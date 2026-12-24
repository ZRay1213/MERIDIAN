"""Local raw archive. Excludes external PDK links, generated simulators and waveforms."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import sys


def archive(base, dest):
    with ZipFile(dest, 'x', ZIP_DEFLATED, compresslevel=3) as z:
        for subdir in ('raw','queue','standalone','explore','followup'):
            for p in sorted((base/subdir).rglob('*')):
                if (not p.is_file() or p.is_symlink() or p.name.startswith('smoke.') or
                    p.suffix in ('.vcd','.vvp','.part','.tmp','.lib') or p.name=='STOP'):
                    continue
                z.write(p,p.relative_to(base))
    with ZipFile(dest) as z:
        if z.testzip() is not None:
            raise RuntimeError('CRC failure')
        print('members', len(z.filelist), 'GDS', sum(f.endswith('/final.gds') for f in z.namelist()))
    with dest.open('rb') as stream:
        digest = hashlib.file_digest(stream,'sha256').hexdigest()
    dest.with_suffix('.zip.sha256').write_text(digest+'  '+dest.name+'\n')
    print(dest, dest.stat().st_size, digest)


if __name__ == '__main__':
    archive(Path(sys.argv[1]), Path(sys.argv[2]))
