"""Recombine two orders at their shared edges, keeping each physical edit group intact."""
import argparse
import csv
import math
from collections import defaultdict
from itertools import pairwise
from pathlib import Path


def cycles(path):
    for a,b in zip(path,path[1:]+path[:1]):
        yield min(a,b),max(a,b)


def partition(a,b):
    ea,eb = set(cycles(a)),set(cycles(b))
    common = ea & eb
    graph = defaultdict(list)
    for x,y in sorted(ea ^ eb):
        graph[x].append(y)
        graph[y].append(x)
    region = {}
    for i in sorted(graph):
        if i in region:
            continue
        stack = [i]
        while stack:
            u = stack.pop()
            if u not in region:
                region[u] = i
                stack.extend(graph[u])
    edits = {}
    for i in set(region.values()):
        edits[i] = [[],[]]
    for part,edges in enumerate((ea,eb)):
        for u,v in sorted(edges-common):
            edits[region[u]][part].append((u,v))
    return common,region,edits


def runs(order,common,region):
    # Each run of non-shared links is a passage through one region.
    shared = [edge in common for edge in cycles(order)]
    n = len(order)
    for i in range(n):
        if shared[i] or not shared[i-1]:
            continue
        j=(i+1)%n
        while not shared[j]:
            j=(j+1)%n
        yield region[order[i]],order[i],order[j]


def split(word):
    # A closed interval of whole regions has just two boundary links.
    # Its internal choices and the remaining choices are independent.
    pending=[word]
    while pending:
        row=pending.pop()
        first,last={},{}
        for k,(i,_,_) in enumerate(row):
            first.setdefault(i,k)
            last[i]=k
        found=False
        for i,left in first.items():
            r=last[i]
            k=left
            while k<=r:
                item=row[k][0]
                if first[item]<left:
                    break
                r=max(r,last[item])
                k+=1
            else:
                if r-left+1==len(row):
                    continue
                pending.append(row[:left]+row[r+1:])
                pending.append(row[left:r+1])
                found=True
                break
        if not found:
            yield row


def choose(row,alt,delta,budget):
    # Locally index the runs in order A. Traversing an A passage flips
    # bit 0. A retained chain connects its exit to the following entrance.
    names=list(dict.fromkeys(i for i,_,_ in row))
    if len(names)==1:
        return {names[0]} if delta[names[0]]<0 else set(),0,True
    number={x:i for i,x in enumerate(names)}
    ports=[a for _,u,v in row for a in (u,v)]
    index={v:i for i,v in enumerate(ports)}
    n=len(ports)
    owner=[number[i] for i,_,_ in row for _ in range(2)]
    mate=[index[alt[v]] for v in ports]
    chain=[(i+1)%n if i&1 else (i-1)%n for i in range(n)]
    weight=[abs(delta[i]) for i in names]
    preferred=sum(1<<i for i,r in enumerate(names) if delta[r]<0)
    infmask=(1<<len(names))-1
    penalty_a=math.fsum(max(-delta[r],0.) for r in names)
    penalty_b=math.fsum(max(delta[r],0.) for r in names)
    best=min(penalty_a,penalty_b)
    answer=0 if penalty_a<=penalty_b else infmask
    visits=0
    eps=1e-9

    def visit(take,fixed,cost):
        nonlocal answer,best,visits
        if cost+eps>=best or visits>=budget:
            return
        visits+=1
        seen=[False]*n
        masks=[]
        for i in range(n):
            if seen[i]:
                continue
            x=i
            mask=0
            while not seen[x]:
                bit=1<<owner[x]
                y=mate[x] if take & bit else x^1
                seen[x]=seen[y]=True
                mask|=bit
                x=chain[y]
            masks.append(mask & ~fixed)
        if len(masks)==1:
            best,answer=cost,take
            return
        # Any successful repair has to switch at least one as yet
        # undecided region touching both sides of each existing cut.
        shared=covered=0
        for mask in masks:
            shared|=covered & mask
            covered|=mask
        pivot=min((mask&shared for mask in masks),key=int.bit_count)
        if not pivot:
            return
        choices=[]
        while pivot:
            bit=pivot&-pivot
            choices.append((weight[bit.bit_length()-1],bit))
            pivot^=bit
        for fee,bit in sorted(choices):
            if visits>=budget or cost+fee+eps>=best:
                break
            # Branch on the first switch in the pivot cut. Earlier
            # switches in this ordering must then stay unchanged.
            fixed|=bit
            visit(take^bit,fixed,cost+fee)

    visit(preferred,0,0.)
    return {r for i,r in enumerate(names) if (answer>>i)&1},visits,visits<budget


def combine(a,b,length,budget=50000):
    stats={'groups':0,'blocks':0,'largest':0,'visited':0,'capped':0}
    if len(a)<4:
        return min((a,b),key=lambda row:math.fsum(length(x,y) for x,y in cycles(row))),stats
    common,region,edits=partition(a,b)
    if not edits:
        return a,stats
    stats['groups']=len(edits)
    delta={i:math.fsum(length(u,v) for u,v in new)-math.fsum(length(u,v) for u,v in old)
           for i,(old,new) in edits.items()}
    if not common:
        return b if math.fsum(delta.values())<0 else a,stats
    word=list(runs(a,common,region))
    alt={}
    for _,x,y in runs(b,common,region):
        alt[x]=y
        alt[y]=x
    use=set()
    for block in split(word):
        switches,count,complete=choose(block,alt,delta,budget)
        use.update(switches)
        stats['visited']+=count
        stats['blocks']+=1
        stats['largest']=max(stats['largest'],len({x for x,_,_ in block}))
        if not complete:
            stats['capped']+=1
    new=set(common)
    for i,options in edits.items():
        new.update(options[int(i in use)])
    graph=defaultdict(list)
    for i,j in new:
        graph[i].append(j)
        graph[j].append(i)
    if len(graph)!=len(a) or any(len(row)!=2 for row in graph.values()):
        raise RuntimeError('New graph is not 2-regular')
    previous,current=a[0],min(graph[a[0]])
    answer=[previous]
    while current!=a[0] and len(answer)<=len(a):
        answer.append(current)
        x,y=graph[current]
        previous,current=current,y if x==previous else x
    if current!=a[0] or len(answer)!=len(a) or set(answer)!=set(a):
        raise RuntimeError('Disconnected child')
    return answer,stats


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def crossover(args,parents,target):
    coords={}
    for filename in [args.input,*args.extra]:
        for row in rows(filename):
            if args.brand!='both' and row['brand']!=args.brand:
                continue
            key=row['id']
            lat,lon=float(row['lat']),float(row['lon'])
            if not key or key in coords or not (-90<=lat<=90 and -180<=lon<=180):
                raise ValueError('Duplicate ID or invalid coordinate')
            coords[key]=tuple(map(math.radians,(lat,lon)))
    names=['',*[r['id'] for r in rows(parents[0])]]
    ix={key:i for i,key in enumerate(names)}
    if not coords or len(names)!=len(ix) or set(names[1:])!=coords.keys():
        raise ValueError('Baseline must cover the complete selected set')
    current=list(range(len(names)))
    points=[None]+[coords[key] for key in names[1:]]

    def arc(i,j):
        if not i or not j:
            return 0.
        u,v=points[i]
        x,y=points[j]
        h=math.sin((x-u)/2)**2+math.cos(x)*math.cos(u)*math.sin((y-v)/2)**2
        return 12742.0176*math.atan2(math.sqrt(min(1,h)),math.sqrt(max(0.,1-h)))

    def total(path):
        return math.fsum(arc(i,j) for i,j in pairwise(path))

    value=initial=total(current)
    for step,source in enumerate(parents[1:],1):
        donor=[0]+[ix[r['id']] for r in rows(source)]
        if len(donor)!=len(ix) or set(donor)!=set(current):
            raise ValueError('All orders must cover the same IDs exactly once')
        previous=value
        current,stats=combine(current,donor,arc)
        value=total(current)
        if value>min(previous,total(donor))+1e-6:
            raise RuntimeError('Crossover lost distance')
        print(args.brand,step,stats,f'joined={value:.6f} saved={previous-value:.6f}',flush=True)
    print(f'Before final polish: {value:.6f}, saved {initial-value:.6f} km',flush=True)
    with target.open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['id'])
        writer.writerows([names[v]] for v in current[1:])


# Each donor starts from the supplied initial order, without using the
# baseline as its starting point. A short, weaker parent can contain a
# valuable local edit which the longer baseline search did not discover.
DONORS = [
    [('wide',49,3)],
    [('wide',50,3)],
    [('wide',51,3)],
    [('wide',48,5)],
    [('resume',47,3),('braid',47,3),('wide',47,3)],
]
POLISH = [('resume',52,1),('braid',52,2)]


def run(args):
    import tempfile
    import relay
    if args.output.resolve() in {p.resolve() for p in (args.input,*args.extra,args.route,args.baseline)}:
        raise ValueError('Refusing to overwrite an input')
    with tempfile.TemporaryDirectory(prefix='feast-portfolio-') as temp:
        folder=Path(temp)
        engine=args.engine
        if engine is None:
            engine=folder/'relay'
            relay.compile_engine(engine)

        def search(source,schedule,prefix,final=None):
            for step,(mode,seed,count) in enumerate(schedule):
                target=(final if final is not None and step+1==len(schedule)
                        else folder/f'{prefix}-{step}.csv')
                relay.run(argparse.Namespace(input=args.input,extra=args.extra,route=source,
                                             output=target,brand=args.brand,mode=mode,seed=seed,
                                             rounds=count,passes=1,start=None,engine=engine))
                source=target
            return source

        parents=[args.baseline]
        for i,plan in enumerate(DONORS):
            parents.append(search(args.route,plan,i))
        joined=folder/'joined.csv'
        crossover(args,parents,joined)
        search(joined,POLISH,'polish',args.output)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input',type=Path,required=True)
    cli.add_argument('--extra',type=Path,action='append',default=[])
    cli.add_argument('--route',type=Path,required=True,help='Initial order before free reordering')
    cli.add_argument('--baseline',type=Path,required=True,help='Best complete route to improve')
    cli.add_argument('--output',type=Path,required=True)
    cli.add_argument('--brand',choices=['both','mcd','kfc'],required=True)
    cli.add_argument('--engine',type=Path,help='search.cpp compiled with -DFEAST_RELAY')
    run(cli.parse_args())
