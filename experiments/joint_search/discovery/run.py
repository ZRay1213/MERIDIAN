"""One reproducible batch with a new work directory, local Ollama or saved replies."""
import argparse
from pathlib import Path
import subprocess
import sys
from contextlib import nullcontext

from ledger import CFG, HERE, read, save, collect
from optimize import inference
from score import report
from test_discovery import frozen, verify


def replay(src, queue):
    queue.mkdir()
    save(queue/'model.json', read(src/'model.json'))
    for f in (src/'cases').glob('*.json'):
        for name, msg in read(f)['messages'].items():
            save(queue/(name+'.ask'), msg['request'])
            save(queue/(name+'.reply'), msg['response'])


def study(out, jobs, saved):
    if jobs < 1 or not __debug__:
        raise ValueError('positive job count and assertions required')
    frozen()
    out = out.resolve()
    out.mkdir(exist_ok=False, parents=True)
    raw = out/'raw'

    def stage(name, *extra):
        subprocess.run([sys.executable, '-B', HERE/(name+'.py'), raw, *map(str, extra)], check=True)

    stage('backend', jobs)
    if saved:
        replay(saved,out/'queue')
    with (nullcontext() if saved else inference(out)):
        stage('learn')
        stage('library')
        stage('transfer', jobs)
    stage('competitors', jobs)
    stage('supplement', jobs)
    evidence = out/'evidence'
    collect(raw, evidence)
    report(evidence)
    verify(evidence, True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--jobs',type=int,default=4,help='back-end workers, discovery uses four independent streams')
    p.add_argument('--replay',type=Path,help='evidence folder containing exact responses. Changed prompts abort.')
    args = p.parse_args()
    study(args.out,args.jobs,args.replay)
