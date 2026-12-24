"""Use the frozen rule bank for a new task and export only a verified implementation."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import sys
import time

from transfer import CFG, PDK, HERE, choose, cost, init, parse, read, result, run_one, save
from transfer import compete, verify_platform, weights
from collect import extract


@contextmanager
def inference(out, external=None):
    """A separate queue worker lets the EDA processes run without network access."""
    if external is not None:
        if read(external/'model.json')['name'] != CFG['model'] or (external/'STOP').exists():
            raise ValueError('expected a running queue worker with the configured model')
        yield external
        return
    queue = out/'queue'
    with (out/'model.log').open('w') as log:
        proc = subprocess.Popen([sys.executable, '-B', HERE/'infer.py', queue], stdout=log, stderr=log)
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError(f'local inference failed, see {log.name}')
                if (queue/'model.json').exists():
                    break
                time.sleep(.1)
            else:
                raise TimeoutError('local inference endpoint did not start')
            yield queue
        finally:
            if queue.exists():
                (queue/'STOP').touch()
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait()


def optimize(task, out, library, arm='llm', queue=None):
    if not __debug__:
        raise RuntimeError('enable assertions')
    q = parse(read(task))
    if q['op'] != 'matmul' and not weights(q):
        raise ValueError('the decomposition search needs at least one nonzero tap')
    bank = read(library)
    if bank['version'] != 1:
        raise ValueError('unknown primitive format')
    verify_platform(PDK)
    out.mkdir(exist_ok=False, parents=True)
    base = out/'workload'
    init(q, base, CFG['seed'])
    save(out/'library.json', bank)
    b = run_one(base, 'baseline', 'baseline')
    if not b['metrics']['feasible']:
        raise RuntimeError('cannot normalize without a feasible baseline, see workload/baseline')
    with inference(out, queue) as server:
        history = compete(base, arm, bank, server)
        save(out/'model.json', read(server/'model.json'))
    records = [b] + [result(base/t['name']) for t in history if t['spec'] is not None]
    pick = choose(records)
    path = base/pick.get('reuse', pick['name'])
    validated = extract(path)
    assert validated['metrics'] == pick['metrics']
    shutil.copyfile(path/'dut.sv', out/'selected.sv')
    data = dict(winner=pick['name'], attempts=1+len(history), physical=path.name,
                train_cost=cost(pick['metrics'], b['metrics']),
                test_cost=cost(pick['metrics'], b['metrics'], True),
                netlist=str((path/'final.v').relative_to(out)),
                gds=str((path/'final.gds').relative_to(out)), validated=validated)
    save(out/'result.json', data)
    print('Selected', pick['name'], 'test cost', data['test_cost'], out/'result.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--arm', choices=['llm','frozen','no_library'], default='llm')
    parser.add_argument('--library', type=Path, default=HERE/'evidence/library.json')
    parser.add_argument('--queue', type=Path, help='optional running infer.py queue dedicated to this workload')
    optimize(**vars(parser.parse_args()))
