"""Integer-only state witnesses for dynamic row-major MatMul and fixed-tap FIR.

See bounds.md for assumptions and proofs. The input even for a single test
represents all signed INT8 streams of that shape. FIR coefficients are fixed.
"""
from collections import Counter
from functools import lru_cache
from math import gcd

D = 256

def _bits(count):
    return (count-1).bit_length()

def _vector(seq):
    if not isinstance(seq, (tuple, list)) or not seq or not all(
             type(a) is int and -128 <= a <= 127 for a in seq):
        raise ValueError("nonempty signed INT8 sequence expected")

def _matrix(a):
    if not isinstance(a, (tuple, list)) or not a:
        raise ValueError("nonempty matrix expected")
    for row in a:
        _vector(row)
        if len(row) != len(a[0]):
            raise ValueError("ragged matrix")
    return len(a),len(a[0])

def _outputs(op,shape,inputs,outputs,first,total,latency,terms,low,high,
             lower,upper,cut,witness):
    if low < -2**31 or high >= 2**31:
        raise ValueError('exact INT32 results not guaranteed')
    assert 0 < lower <= upper and latency <= total
    return dict(op=op,shape=shape,input_words=inputs,output_words=outputs,
                protocol_cycles=total,first_output_cycle=first,
                io_cycles_lb=max(inputs,outputs),latency_cycles_lb=latency,
                protocol_outputs_per_cycle=outputs/total,terms=terms,
                result_min=low,result_max=high,
                result_width_bits=1+max(high.bit_length(),max(0,-low-1).bit_length()),
                history_bits_lb=_bits(lower),history_bits_ub=_bits(upper),
                history_bits_exact=_bits(lower)==_bits(upper),
                history_cut=cut,witness=witness)

# Coefficients of the union cardinality for 255 nonzero INT8 multipliers.
# For every dimension m the number is sum_l coeff[l] * l**m, including zero.
# Rebuild and check these constants with palette_coefficients().
_COEFF = {1:1701,2:-46,3:-1101,4:-22,5:-181,7:5,8:-14,9:-146,11:-41,13:-12,
          15:-54,16:-6,17:44,19:-14,21:2,23:-52,25:44,29:-12,31:8,32:-16,
          37:-60,43:46,51:-62,63:11,64:-22,85:-63,127:64,128:-128,255:-127,256:255}

def palette_coefficients(values=range(-128,128)):
    """Regenerate the finite product-palette certificate, no dependencies."""
    terms={}
    for b in values:
        if not b:
            continue
        palette=frozenset(a*b for a in values)
        delta=Counter({palette:1})
        for subset,n in terms.items():
            delta[subset & palette]-=n
        for subset,n in delta.items():
            terms[subset]=terms.get(subset,0)+n
            if not terms[subset]:
                del terms[subset]
    coeff=Counter()
    for subset,n in terms.items():
        coeff[len(subset)]+=n
    return {size:c for size,c in coeff.items() if c}

@lru_cache(maxsize=256)
def product_palette(m):
    return sum(c*size**m for size,c in _COEFF.items())

def _mat_counts(m,k,n,early=False,alphabet=D,palette=product_palette):
    """Peak prefix-state bounds. Optional smaller alphabets support exhaustive tests."""
    u=alphabet
    best=u**(m*k)
    upper=best
    best_cut=m*k
    witness=dict(method='live_A',full_rows=0,extra_cols=0)

    # A complete earlier row of B contributes one scalar product per result.
    # The extreme products over [-u/2, u/2-1] are -u/2*(u/2-1) and (u/2)**2.
    def span(p):
        if not p:
            return 1
        return palette(1) if p==1 else (u//2)*(u-1)*p+1

    for p in range(k+1):
        # Save all useful raw data or the live A columns plus previous sums.
        # q maximizers need enumeration only if results have already been emitted.
        if p==k:
            rows=m-int(early)
            upper=max(upper,min(u**(k*(rows+n)),span(p)**(rows*n)))
        elif p==k-1 and early:
            for q in range(n):
                upper=max(upper,u**m*min(u**(p*(m+n)+q),
                    span(p)**(m*n-q)*u**q,
                    span(p)**(m*(n-q))*span(p+1)**((m-1)*q)))
        else:
            upper=max(upper,u**(m*(k-p)+n-1)*min(u**(p*(m+n)),span(p)**(m*n)))

    def consider(p,q,count,method,d,mask=0):
        nonlocal best,best_cut,witness
        if count>best:
            best=count
            best_cut=m*k+p*n+q
            witness=dict(method=method,full_rows=p,extra_cols=q,vector_size=d,
                         independent_anchors=p,vector_palette=palette(d),
                         projected_rows=mask)

    for orient,d,h in [('column_anchors',m,n),('row_anchors',n,m)]:
        ordered=1
        for p in range(min(m,n,k)+1):
            if p:
                ordered*=palette(d)-palette(p-1)
            if early and p==k:
                # The first output row has already been emitted.
                continue
            constant=ordered*u**(p*(h-p))
            consider(p,0,constant*u**(m*(k-p)),orient,d)
            if orient!='column_anchors' or p>=k:
                continue
            # Leave p clean anchor columns to the right. On the final B row in
            # early mode the first output coordinate is no longer available in
            # each dirty column. Ensure the other coordinates alone suffice.
            q=n-max(1,p)
            mask=int(early and p==k-1)
            if not q or p+mask>=m:
                continue
            if mask:
                partial=1
                for i in range(p):
                    partial*=palette(m)-palette(i+1)
                constant=partial*u**(p*(n-p))
            # The exceptional live vector in the span can still be used with
            # the q extra B entries set to zero.
            live=((u**m-u**(p+mask))*u**q+u**(p+mask))*u**(m*(k-p-1))
            consider(p,q,constant*live,orient,d,mask)

    if early and k<=min(m-1,n):
        # Construct the remaining product with exactly m-1 rows.
        for orient,d,h in [('column_anchors',m-1,n),('row_anchors',n,m-1)]:
            count=u**(k*(h-k))
            for i in range(k):
                count*=palette(d)-palette(i)
            consider(k,0,count,orient,d,1)
    return best,upper,best_cut,witness

def _matmul(a,b,early):
    m,k=_matrix(a)
    k2,n=_matrix(b)
    if k2!=k:
        raise ValueError("incompatible matrix shapes")
    if 16384*k >= 2**31:
        raise ValueError('exact INT32 results not guaranteed')
    inputs=(m+n)*k
    outputs=m*n
    best,upper,best_cut,witness=_mat_counts(m,k,n,early)
    first=m*k+(k-1)*n+1
    cycles=inputs+outputs-(n if early else 0)
    out=_outputs('matmul',dict(M=m,K=k,N=n),inputs,outputs,
                 first if early else inputs+1,cycles,first-1+outputs,m*k*n,
                 -16256*k,16384*k,best,upper,best_cut,witness)
    out.update(protocol='early' if early else 'serial',
               first_causal_cycle=first,last_value_cycles_lb=first-1+outputs,
               overlap_savable_cycles=0 if early else n,
               steady_savable_cycles=cycles-max(inputs,outputs),
               full_A_bits_lb=8*m*k,raw_inputs_bits=8*inputs,
               classical_terms_per_cycle=m*k*n/cycles)
    return out

def _sum_count(coefficients):
    """Count distinct integer weighted sums by binary digit additions."""
    bits=1
    for a in coefficients:
        if a:
            for j in range(8):
                bits |= bits << (abs(a)<<j)
    return bits.bit_count()

def _fir(a,b):
    _vector(a)
    _vector(b)
    length,k=len(a),len(b)
    if k>length:
        raise ValueError("taps exceed frame length")
    out_count=length-k+1
    support=[i for i,x in enumerate(b) if x]
    delay=support[-1] if support else 0
    r=min(delay,out_count)
    lower=upper=D**r
    tail=None
    if 0<r<delay:
        # Across a short frame, fix one suffix representative per attainable
        # last partial sum. Earlier r-1 pivot bytes remain independently free.
        if sum(abs(x) for x in b[r:delay+1])<=2**15:
            tail=_sum_count(b[r:delay+1])
            lower=D**(r-1)*tail
        upper=D**delay
        width=g=0
        box=1
        for idx in range(delay,0,-1):
            width+=abs(b[idx])*255
            g=gcd(g,abs(b[idx]))
            if idx<=r:
                box*=width//g+1
        upper=min(upper,box)
        if r==1 and tail is not None:
            upper=tail
    witness=dict(method='last_nonzero_tap',delay=delay,pivots=r,tail_sum_count=tail)
    y=_outputs('fir',dict(L=length,K=k),length,out_count,k,length,length,k*out_count,
            sum(min(-128*x,127*x) for x in b),sum(max(-128*x,127*x) for x in b),
            lower,upper,k-1,witness)
    first=k-support[0] if support else 1
    y.update(protocol='fir',overlap_savable_cycles=0,steady_savable_cycles=0,
             first_causal_cycle=first,last_value_cycles_lb=first+out_count-1,
             nonzero_terms=len(support)*out_count,raw_delay_bits=8*(k-1),
             effective_delay=delay)
    return y

def bounds(task, early=False):
    """Return a JSON-serializable record. No runtime operand values are fixed."""
    op=task['op']
    if op=='matmul':
        return _matmul(task['a'],task['b'],early)
    if op=='fir':
        if early:
            raise ValueError('early output mode is specific to matmul')
        return _fir(task['a'],task['b'])
    raise ValueError('expected matmul or fir')


def early_bounds(task):
    return bounds(task,early=True)
