"""Contract SCCs, then lift a feasible maximum flow to the original graph."""
from collections import deque
from .cut import solve, verify

def partition(n, edges):
    adj = [[] for _ in range(n)]
    rev = [[] for _ in range(n)]
    for k, (i, j) in enumerate(edges):
        adj[i].append((j,k))
        rev[j].append((i,k))
    # Iterative Kosaraju. The large component exceeds Python's recursion limit.
    seen = bytearray(n)
    order = []
    for i in range(n):
        if seen[i]: continue
        todo = [i]
        while todo:
            v = todo.pop()
            if v < 0:
                order.append(~v)
            elif not seen[v]:
                seen[v] = 1
                todo.append(~v)
                todo.extend(w for w,_ in adj[v] if not seen[w])
    ids = [-1]*n
    roots = []
    for i in reversed(order):
        if ids[i] >= 0: continue
        ids[i] = len(roots)
        roots.append(i)
        stack = [i]
        while stack:
            v = stack.pop()
            for w,_ in rev[v]:
                if ids[w] < 0:
                    ids[w] = ids[v]
                    stack.append(w)
    return ids,roots,adj,rev

def contracted(d, edges):
    ids,roots,adj,rev = partition(len(d),edges)
    weights = [0]*len(roots)
    for i,v in enumerate(d): weights[ids[i]] += v
    cross = {}
    for k,(i,j) in enumerate(edges):
        if ids[i] != ids[j]:
            cross.setdefault((ids[i],ids[j]),k)
    pairs = list(cross)
    small = solve(weights,pairs)
    optimum = verify(weights,pairs,small)
    flow = iter(small['flow'])
    # Initially saturate both sets of terminal arcs inside each SCC.
    # The smaller side cancels internally, the surplus goes through the cut.
    slack = [abs(v)-(next(flow) if v else 0) for v in weights]
    unary = []
    balance = [0]*len(d)
    for i,v in enumerate(d):
        if not v: continue
        c = ids[i]
        leave = min(abs(v),slack[c]) if v*weights[c]>0 else 0
        slack[c] -= leave
        unary.append(abs(v)-leave)
        balance[i] = unary[-1] if v<0 else -unary[-1]
    internal = [0]*len(edges)
    for k in cross.values():
        i,j = edges[k]
        f = next(flow)
        internal[k] = f
        balance[i] -= f
        balance[j] += f
    # Send positive residuals to the root via the reverse tree. Then
    # distribute deficits via the forward tree.
    def forest(graph):
        used = bytearray(len(d))
        queue = deque(roots)
        for root in roots: used[root] = 1
        tree = []
        while queue:
            v = queue.popleft()
            for w,k in graph[v]:
                if ids[v]==ids[w] and not used[w]:
                    used[w] = 1
                    queue.append(w)
                    tree.append((v,w,k))
        if not all(used): raise ValueError('disconnected component')
        return reversed(tree)
    # Collect every positive residual (even across deficit nodes).
    excess = [max(0,v) for v in balance]
    for i,j,k in forest(rev):
        f = excess[j]
        internal[k] += f
        excess[i] += f
        balance[i] += f
        balance[j] -= f
    for i,j,k in forest(adj):
        f = -balance[j]
        if f<0: raise ValueError('positive residual')
        internal[k] += f
        balance[i] -= f
        balance[j] = 0
    if any(balance): raise ValueError('unbalanced component')
    cert = dict(x=[small['x'][k] for k in ids],flow=unary+internal)
    if verify(d,edges,cert)!=optimum: raise ValueError('SCC lifting')
    return cert,dict(nodes=len(roots),edges=len(pairs),objective=optimum)
