"""Standalone feasibility probes; no SpiceLabs or external dependencies."""
from collections import deque
from itertools import combinations
import random

def components(vertices, edges):
    adj={v:set() for v in vertices}
    for a,b in edges: adj[a].add(b); adj[b].add(a)
    groups=set(); seen=set()
    for v in vertices:
        if v in seen: continue
        q=[v]; group={v}; seen.add(v)
        while q:
            for n in adj[q.pop()]-seen: seen.add(n); group.add(n); q.append(n)
        groups.add(frozenset(group))
    return groups

def extract(segments, terminals, junctions):
    # Split orthogonal segments into unit edges. At unmarked crossings,
    # horizontal and vertical tracks remain distinct.
    tracks=set(); edges=[]
    for a,b in segments:
        x,y=a; X,Y=b
        assert (x==X) != (y==Y)
        axis='h' if y==Y else 'v'; dx=(X>x)-(X<x); dy=(Y>y)-(Y<y)
        while (x,y)!=(X,Y):
            p=(x,y,axis); x+=dx; y+=dy; q=(x,y,axis)
            tracks.update((p,q)); edges.append((p,q))
    for x,y in junctions:
        assert (x,y,'h') in tracks and (x,y,'v') in tracks
        edges.append(((x,y,'h'),(x,y,'v')))
    for name,track in terminals.items():
        assert track in tracks; edges.append((name,track))
    return {frozenset(g & terminals.keys()) for g in components(tracks|terminals.keys(),edges) if g & terminals.keys()}

s=[((0,2),(4,2)),((2,0),(2,4))]; t={'a':(0,2,'h'),'b':(4,2,'h'),'c':(2,0,'v'),'d':(2,4,'v')}
assert extract(s,t,set())=={frozenset('ab'),frozenset('cd')}
assert extract(s,t,{(2,2)})=={frozenset('abcd')}
print('E1: crossing and explicit junction distinguished (2/2)')
# Hierarchical alias equivalence: two instances with same local net name.
v=['L.a','L.b','R.a','R.b','L.n','R.n','root.mid','root.in','root.out']
e=[('L.a','L.n'),('L.b','L.n'),('R.a','R.n'),('R.b','R.n'),('root.in','L.a'),('root.out','R.b')]
assert len(components(v,e))==3
assert len(components(v,e+[('root.mid','L.b'),('root.mid','R.a')]))==1
print('E2: scoped alias isolation and transitive merge (2/2)')

def route(start,goal,blocked,size):
    q=deque([start]); prev={start:None}
    while q:
        p=q.popleft()
        if p==goal:
            path=[]
            while p is not None: path.append(p); p=prev[p]
            return path[::-1]
        for dx,dy in [(1,0),(0,1),(-1,0),(0,-1)]:
            n=p[0]+dx,p[1]+dy
            if 0<=n[0]<size and 0<=n[1]<size and n not in blocked and n not in prev: prev[n]=p; q.append(n)
    return None
rng=random.Random(42); success=0
for _ in range(200):
    blocked={(x,y) for x in range(12) for y in range(12) if rng.random()<.22}-{(0,0),(11,11)}
    p=route((0,0),(11,11),blocked,12)
    if p:
        success+=1; assert p[0]==(0,0) and p[-1]==(11,11) and not set(p)&blocked
        assert all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(p,p[1:]))
        assert p==route((0,0),(11,11),blocked,12)
print(f'E3: {success}/200 single-net obstacle grids routed; {200-success} no path; all returned paths valid and deterministic')
