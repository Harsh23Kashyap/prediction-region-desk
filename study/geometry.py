"""Closed one-dimensional regions; weights use exact represented-float ratios."""
import math

def merge(regions):
    result=[]
    for low,high in sorted(regions):
        assert math.isfinite(low) and math.isfinite(high) and low<=high
        if result and low<=result[-1][1]:
            result[-1][1]=max(result[-1][1],high)
        else:
            result.append([low,high])
    return result

def length(regions):
    return math.fsum(high-low for low,high in regions)

def contains(regions,value):
    return any(low<=value<=high for low,high in regions)

def integer_weights(intervals,target=.9):
    ratios=[float(row['p']).as_integer_ratio() for row in intervals]
    tn,td=float(target).as_integer_ratio()
    scale=max([td]+[den for _,den in ratios])
    return [num*(scale//den) for num,den in ratios],tn*(scale//td)

def level_set(intervals,target=.9):
    if not intervals:return []
    weights,threshold=integer_weights(intervals,target)
    events={}
    for row,weight in zip(intervals,weights):
        assert 0<=row['p']<=1 and row['lo']<=row['hi']
        events.setdefault(row['lo'],[0,0])[0]+=weight
        events.setdefault(row['hi'],[0,0])[1]+=weight
    endpoints=sorted(events);active=0;regions=[]
    for index,point in enumerate(endpoints):
        entering,leaving=events[point]
        at_point=active+entering
        if at_point>=threshold:regions.append([point,point])
        active=at_point-leaving
        if index+1<len(endpoints) and active>=threshold:
            regions.append([point,endpoints[index+1]])
    assert active==0
    return merge(regions)

def descending_union(intervals,target=.9):
    ordered=sorted(intervals,key=lambda row:(-row['p'],row['state']))
    weights,threshold=integer_weights(ordered,target);total=0;selected=[]
    for row,weight in zip(ordered,weights):
        if total>=threshold:break
        selected.append([row['lo'],row['hi']]);total+=weight
    return merge(selected)
