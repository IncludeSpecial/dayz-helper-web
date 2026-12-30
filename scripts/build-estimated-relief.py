#!/usr/bin/env python3
"""Estimate object-origin Y surface from licensed Central Economy clusters.

Default excludes standing trees and buildings. Optional independently checked
per-class tree-origin offsets. No claim of terrain ground truth.
Output is masked where there is inadequate nearby sample support.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter

REV="7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE=f"https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/{REV}"
REGIONS={
    "chernarus":("dayzOffline.chernarusplus",15360),
    "livonia":("dayzOffline.enoch",12800),
    "sakhal":("dayzOffline.sakhal",15360),
    "nasdara":("dayzOffline.nasdara",16384),
}
# Livonia demonstrates standing tree model origins have a systematic vertical
# bias. Stumps and fallen trees, ordinary paths/roads/rails track its published
# relative elevation closely. Restrict other worlds to these transferable
# class families. Nasdara has standing FigTrees and path groups only: exclude
# the uncalibrated FigTrees entirely.
TREE=re.compile(r"^(piceaabies|pinussylvestris|fagussylvatica|quercusrobur|betulapendula).*(stump|fallen)",re.I)
PATH=re.compile(r"^(path|roadmud|roadgrav|rail)",re.I)
MAX_SUPPORT_M=100.0
NEIGHBOR_RADIUS_M=150.0
BIN_M=5.0

def class_kind(name):
    if PATH.match(name) and not re.search(r"underground|tunnel|bunker|bridge|quarry",name,re.I):
        return "path/road/rail"
    if TREE.match(name):
        return "stump/fallen"
    return None

def git_blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def select_sources(root,region):
    directory,_=REGIONS[region]
    entries=json.loads((root/"tree.json").read_text())["tree"]
    paths=[]
    for e in entries:
        name=e["path"]
        if not name.startswith(directory+"/mapgroupcluster") or not name.endswith(".xml"): continue
        if region=="nasdara" and Path(name).stem[-2:] in ("03","04","05"):continue
        p=root/name
        if git_blob(p)!=e["sha"]:raise ValueError(f"source mismatch {name}")
        paths.append((p,name,e["sha"]))
    if not paths:raise ValueError(f"No approved cluster sources for {region}")
    return sorted(paths,key=lambda r:r[1])

def read_samples(root,region):
    _,size=REGIONS[region]
    sources=select_sources(root,region)
    rows=[];counts=Counter()
    for path,_,_ in sources:
        for _,e in ET.iterparse(path,events=["end"]):
            if e.tag=="group":
                kind=class_kind(e.get("name",""))
                if kind:
                    try:x,y,z=map(float,e.get("pos","").split())
                    except ValueError:x=y=z=float("nan")
                    if np.isfinite([x,y,z]).all() and 0<=x<=size and 0<=z<=size and -25<=y<=1500:
                        counts[kind]+=1
                        rows.append((x,z,y))
            e.clear()
    points=np.array(rows,dtype=np.float64)
    if len(points)<10:raise ValueError(f"Too few candidate samples for {region}")
    return points,counts,[{"path":name,"gitBlobSha1":sha} for _,name,sha in sources]

def aggregate(points,bin_m=BIN_M):
    # Median within small spatial bins, reducing duplicated model-origin
    # positions and correlated variants without inventing observations.
    bins=np.floor(points[:,:2]/bin_m).astype(np.int64)
    _,inv=np.unique(bins,axis=0,return_inverse=True)
    order=np.argsort(inv,kind="stable")
    splits=np.flatnonzero(np.diff(inv[order]))+1
    return np.array([np.median(points[g],axis=0) for g in np.split(order,splits)])

def reject_outliers(points):
    tree=cKDTree(points[:,:2])
    d,idx=tree.query(points[:,:2],k=9,distance_upper_bound=80.0)
    d,idx=d[:,1:],idx[:,1:]
    valid=np.isfinite(d)
    safe=np.minimum(idx,len(points)-1)
    nearby=np.where(valid,points[safe,2],np.nan)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        med=np.nanmedian(nearby,axis=1)
        md=np.nanmedian(np.where(valid,d,np.nan),axis=1)
    # Reject isolated origins on improbable vertical discrepancies from their
    # immediate peers; tolerance expands with spacing so real steep hills are
    # not automatically erased. If no peers exist, retain as an observation,
    # but later mask under-supported raster cells.
    keep=(valid.sum(axis=1)<4)|(np.abs(points[:,2]-med)<=np.maximum(12.0,6.0+0.75*md))
    return points[keep],int((~keep).sum())

def predict(points,tree,xy):
    distances,ids=tree.query(xy,k=8,distance_upper_bound=NEIGHBOR_RADIUS_M,workers=-1)
    valid=np.isfinite(distances)
    safe=np.minimum(ids,len(points)-1)
    safe_d=np.where(valid,distances,1.0)
    weights=np.where(valid,1/np.maximum(safe_d,2.0)**2,0.0)
    sums=weights.sum(axis=1)
    estimate=(weights*points[safe,2]).sum(axis=1)/np.maximum(sums,1e-12)
    # Approximation quality: adjacent physical points in different bearings,
    # not just an unbounded nearest-neighbour fill. Alpha is ordinal support,
    # not a statistical confidence interval or validated terrain error.
    pos=points[safe,:2]-xy[:,None,:]
    quadrants=(pos[:,:,0]>=0).astype(np.uint8)+2*(pos[:,:,1]>=0).astype(np.uint8)
    qcount=sum((valid&(quadrants==q)).any(axis=1) for q in range(4))
    # Angular gap <= 180° is the equivalent of the query being inside (or on)
    # the convex hull of its local neighbours. Do not extrapolate into one-sided
    # gaps, offshore, or between disconnected islands. This is not a coastline
    # mask: narrow gaps can still be bracketed by sample points on both sides.
    angles=np.sort(np.where(valid,np.arctan2(pos[:,:,1],pos[:,:,0]),np.inf),axis=1)
    count=valid.sum(axis=1)
    gaps=np.zeros((len(xy),angles.shape[1]-1),dtype=np.float64)
    both=np.isfinite(angles[:,:-1])&np.isfinite(angles[:,1:])
    np.subtract(angles[:,1:],angles[:,:-1],out=gaps,where=both)
    last=angles[np.arange(len(xy)),np.maximum(count-1,0)]
    with np.errstate(invalid="ignore"):
        wrap=np.where(count>0,2*np.pi+angles[:,0]-last,np.inf)
    max_gap=np.maximum(gaps.max(axis=1),wrap)
    nearest=distances[:,0]
    supported=(nearest<=MAX_SUPPORT_M)&(count>=3)&(max_gap<=np.pi+1e-8)
    strong=supported&(nearest<=40)&(valid.sum(axis=1)>=4)&(qcount>=3)
    medium=supported&(nearest<=70)&(qcount>=2)
    alpha=np.where(strong,255,np.where(medium,180,np.where(supported,100,0))).astype(np.uint8)
    return np.where(supported,estimate,np.nan),alpha

def holdout(points):
    # Spatially blocked validation holds out complete 100m bins, not random
    # nearby duplicate samples. It measures interpolation of object Y only.
    block=np.floor(points[:,:2]/100).astype(np.int64)
    test=((block[:,0]*73856093 ^ block[:,1]*19349663)%5)==0
    if not test.any() or (~test).sum()<8:return {"heldout":0,"supported":0}
    train=points[~test];validation=points[test]
    estimated,alpha=predict(train,cKDTree(train[:,:2]),validation[:,:2])
    good=np.isfinite(estimated)
    result={"method":"100m spatial blocks, deterministic 20% holdout","heldout":int(test.sum()),
            "supported":int(good.sum()),"coverage":round(float(good.mean()),5)}
    if good.any():
        err=np.abs(estimated[good]-validation[good,2])
        result.update(maeM=round(float(err.mean()),3),medianAbsM=round(float(np.median(err)),3),
                      p95AbsM=round(float(np.quantile(err,.95)),3))
        for value in (255,180,100):
            subset=(alpha[good]==value)
            if subset.any():
                result[f"support{value}"]={"count":int(subset.sum()),"p95AbsM":round(float(np.quantile(err[subset],.95)),3)}
    return result

def grid_predict(points,size,pixels):
    output=np.empty((pixels,pixels),np.float32)
    mask=np.empty((pixels,pixels),np.uint8)
    tree=cKDTree(points[:,:2])
    x=(np.arange(pixels)+.5)/pixels*size
    z=size-(np.arange(pixels)+.5)/pixels*size
    for start in range(0,pixels,32):
        stop=min(start+32,pixels)
        xx,zz=np.meshgrid(x,z[start:stop])
        value,alpha=predict(points,tree,np.column_stack([xx.ravel(),zz.ravel()]))
        output[start:stop]=value.reshape(stop-start,pixels)
        mask[start:stop]=alpha.reshape(stop-start,pixels)
    return output,mask

def smooth_display(values,mask,sigma=1.5):
    # Confidence-weighted normalized convolution. Preserve the exact support
    # footprint: no gap filling. This affects display only, not saved Y grid
    # or statistics. A gently smoothed color ramp suppresses quantization
    # and point-origins without adding altitude contour claims.
    valid=(mask>0)&np.isfinite(values)
    weight=np.where(valid,mask.astype(np.float32)/255,0)
    total=gaussian_filter(np.where(valid,np.nan_to_num(values)*weight,0),sigma)
    support=gaussian_filter(weight,sigma)
    smoothed=np.divide(total,support,out=np.zeros_like(total),where=support>1e-6)
    return np.where(valid,smoothed,np.nan)

def render(values,mask,lo,hi):
    # Relative styling only; no metre-scaled contours on an estimated surface.
    display=smooth_display(values,mask)
    fraction=np.clip((display-lo)/max(1.0,hi-lo),0,1)
    frac=np.nan_to_num(fraction)
    palette=np.array([[101,128,100],[166,169,114],[216,201,156]],dtype=float)
    rgb=np.stack([np.interp(frac,[0,.5,1],palette[:,c]) for c in range(3)],axis=-1)
    dy,dx=np.gradient(display)
    dx=np.nan_to_num(dx,nan=0.0);dy=np.nan_to_num(dy,nan=0.0)
    light=(.65+.48*dx+.48*dy)/np.sqrt(1+dx*dx+dy*dy)
    rgb*=np.clip(.82+light*.32,.64,1.2)[...,None]
    return np.dstack([np.uint8(np.clip(rgb,0,255)),mask])

def tga_8bit(path):
    b=path.read_bytes()
    if struct.unpack("<BBBHHBHHHHBB",b[:18])!=(0,0,11,0,0,0,0,0,4096,4096,8,32):
        raise ValueError("Unexpected elevation TGA header")
    out=bytearray();i=18
    while len(out)<4096**2:
        code=b[i];i+=1;n=(code&127)+1
        if code&128:out.extend([b[i]]*n);i+=1
        else:out.extend(b[i:i+n]);i+=n
    if len(out)!=4096**2 or i!=len(b):raise ValueError("Invalid TGA RLE")
    return np.frombuffer(out,dtype=np.uint8).reshape((4096,4096))

def livonia_check(root,points):
    image=tga_8bit(root/"elevation.tga")
    size=REGIONS["livonia"][1]
    ix=np.rint(points[:,0]/size*4095).astype(int).clip(0,4095)
    iz=np.rint(points[:,1]/size*4095).astype(int).clip(0,4095)
    gray=image[4095-iz,ix].astype(float)
    slope,offset=np.polyfit(gray,points[:,2],1)
    err=np.abs(points[:,2]-(gray*slope+offset))
    return {"reference":"CETool/Enoch/layers/elevation.tga relative grayscale","referenceBlobSha1":git_blob(root/"elevation.tga"),
            "method":"linear fit to object origins, reference grayscale not absolute ground truth",
            "pearson":round(float(np.corrcoef(gray,points[:,2])[0,1]),6),
            "slopeMPerGray":round(float(slope),6),"offsetM":round(float(offset),6),
            "medianAbsFitM":round(float(np.median(err)),3),"p95AbsFitM":round(float(np.quantile(err,.95)),3)}

STANDING=re.compile(r"^(figtree[123]|piceaabies|pinussylvestris|fagussylvatica|quercusrobur|betulapendula)",re.I)

def fold(xy):
    blocks=np.floor(xy/1000).astype(np.int64)
    return (blocks[:,0]*73856093 ^ blocks[:,1]*19349663)%5

def standing_candidates(root,region):
    rows=[];names=[]
    _,size=REGIONS[region]
    for f,_,_ in select_sources(root,region):
        for _,e in ET.iterparse(f,events=['end']):
            if e.tag=='group':
                name=e.get('name','').lower()
                if STANDING.match(name) and 'stump' not in name and 'fallen' not in name:
                    try:x,y,z=map(float,e.get('pos','').split())
                    except ValueError:x=y=z=float('nan')
                    if np.isfinite([x,y,z]).all() and 0<=x<=size and 0<=z<=size and -25<=y<=1500:
                        rows.append((x,z,y));names.append(name)
            e.clear()
    return np.array(rows,dtype=float),np.array(names)

def calibrate(root,region,ground):
    standing,cls=standing_candidates(root,region)
    if not len(standing):return np.empty((0,3)),{}
    d,ids=cKDTree(ground[:,:2]).query(standing[:,:2],k=1)
    standing_fold=fold(standing[:,:2]);ground_fold=fold(ground[:,:2])
    same_fold=standing_fold==ground_fold[ids]
    paired=(d<=7.5)&same_fold
    residual=standing[:,2]-ground[ids,2]
    selected={}
    blocks=np.floor(standing[:,:2]/1000).astype(np.int64)
    for name in sorted(set(cls)):
        train=paired&(cls==name)&(standing_fold<=2)
        valid=paired&(cls==name)&(standing_fold==3)
        test=paired&(cls==name)&(standing_fold==4)
        nblocks=np.unique(blocks[train],axis=0).shape[0]
        if train.sum()<80 or valid.sum()<20 or test.sum()<20 or nblocks<10:continue
        offset=float(np.median(residual[train]))
        val_err=np.abs(residual[valid]-offset); final_err=np.abs(residual[test]-offset)
        val_bias=float(np.median(residual[valid])-offset);final_bias=float(np.median(residual[test])-offset)
        val_p95=float(np.quantile(val_err,.95));final_p95=float(np.quantile(final_err,.95))
        accepted=abs(val_bias)<=.75 and val_p95<=4.2
        print(region,name,'train/validation/final',train.sum(),valid.sum(),test.sum(),'blocks',nblocks,'offset',round(offset,3),'val/final p95',round(val_p95,3),round(final_p95,3),'val/final bias',round(val_bias,3),round(final_bias,3),'valAccepted',accepted)
        # A final failure disqualifies this class. Never refit on test labels.
        if accepted and abs(final_bias)<=.75 and final_p95<=4.2:
            selected[name]={"offsetM":round(offset,6),"trainPairs":int(train.sum()),"validationPairs":int(valid.sum()),
                "finalTestPairs":int(test.sum()),"trainBlocks":nblocks,"validationP95AbsM":round(val_p95,3),
                "finalTestP95AbsM":round(final_p95,3),"finalTestMedianBiasM":round(final_bias,3)}
    pieces=[]
    for name,item in selected.items():
        pts=standing[cls==name].copy();pts[:,2]-=item["offsetM"];pieces.append(pts)
    return np.concatenate(pieces,axis=0) if pieces else np.empty((0,3)),selected

def compare_final(ground,corrected):
    labels=fold(ground[:,:2])==4
    train=ground[~labels];test=ground[labels]
    combined,_=reject_outliers(aggregate(np.concatenate([train,corrected],axis=0)))
    def eval(points):
        pred,alpha=predict(points,cKDTree(points[:,:2]),test[:,:2])
        good=np.isfinite(pred)
        err=np.abs(pred[good]-test[good,2])
        return {"method":"1km spatial blocks, final fold4 ground observations only; standing offsets fitted folds0–2, selected using fold3; no final ground points in interpolation",
            "heldout":len(test),"supported":int(good.sum()),"coverage":round(float(good.mean()),5),
            "maeM":round(float(err.mean()),3) if len(err) else None,
            "medianAbsM":round(float(np.median(err)),3) if len(err) else None,
            "p95AbsM":round(float(np.quantile(err,.95)),3) if len(err) else None}
    return eval(train),eval(combined)

def build(root,output,region,pixels,calibrated_standing=False):
    raw,counts,sources=read_samples(root,region)
    binned=aggregate(raw)
    points,rejected=reject_outliers(binned)
    if len(points)<10:raise ValueError("Insufficient non-outlier samples")
    validation=holdout(points)
    calibration=None
    if calibrated_standing and region in ("chernarus","nasdara"):
        # Offsets trained from folds0–2, selected using spatial fold3 with
        # separate fold4 fail-closed check. Surface comparison with withheld
        # ground observations in fold4 is an additional validation, not an
        # unbiased independent ground-truth DEM accuracy guarantee.
        corrected,selected=calibrate(root,region,points)
        baseline_final,enhanced_final=compare_final(points,corrected)
        threshold=10.0 if region=="chernarus" else 6.0
        if not len(corrected) or enhanced_final["p95AbsM"] is None or enhanced_final["p95AbsM"]>threshold:
            raise ValueError(f"{region}: corrected-tree surface failed validation: {enhanced_final}")
        calibration={"method":"nearest retained ground observation within 7.5m, same 1km spatial fold; train offsets on folds0–2 with separate validation3 and fail-closed test4; class bias ≤0.75m and p95 ≤4.2m",
            "sourceClassOffsets":selected,"correctedStandingCount":len(corrected),
            "baselineFinalGroundHoldout":baseline_final,"enhancedFinalGroundHoldout":enhanced_final}
        points,extra_rejected=reject_outliers(aggregate(np.concatenate([points,corrected],axis=0)))
        rejected+=extra_rejected
        validation=enhanced_final
    _,size=REGIONS[region]
    values,mask=grid_predict(points,size,pixels)
    lo,hi=np.quantile(points[:,2],[.02,.98])
    output.mkdir(parents=True,exist_ok=True)
    stem=f"{region}-estimated-relief"
    # Float32 NaN outside the support mask. The map can display WEBP overlay
    # separately from original satellite/relative relief without pretending
    # there is a contiguous measured digital elevation model.
    np.save(output/(stem+".npy"),values,allow_pickle=False)
    Image.fromarray(mask).save(output/(stem+"-support.webp"),lossless=True)
    Image.fromarray(render(values,mask,float(lo),float(hi)),"RGBA").save(output/(stem+".webp"),quality=90,method=4)
    report={"schema":"dayz-ce-estimated-object-y-v1","region":region,"sourceRevision":REV,"source":SOURCE,"sources":sources,
            "license":"ADPL-SA","attribution":"© Bohemia Interactive a.s. — ADPL-SA",
            "worldSizeM":size,"pixels":pixels,"pixelSpacingM":size/pixels,
            "orientation":"north-first image rows, x east / z north",
            "measurement":("estimated in-game Y from nearby selected ground-like classes and, where validated, class-offset corrected standing tree origins; NOT measured terrain elevation" if calibration is not None else "estimated in-game object-origin Y from nearby selected ground-like classes, NOT measured terrain elevation"),
            "supportLegend":{"0":"no adequate nearby samples","100":"weak support","180":"moderate support","255":"strong support"},
            "supportMethod":"nearest sample within 100m, >=3 neighbors within 150m, query in convex hull of up to 8 nearest samples; 40m strong / 70m moderate, alpha indicates ordinal support not an uncertainty interval",
            "coastCaveat":"Support mask is not coastline data; narrow water gaps between neighboring observations may still interpolate, so use as an optional overlay, not a land/water classification.",
            "sampleCounts":dict(counts),"rawCount":len(raw),"binnedCount":len(binned),"rejectedLocalOutliers":rejected,
            "usedCount":len(points),"objectOriginYRangeM":[round(float(points[:,2].min()),3),round(float(points[:,2].max()),3)],
            "supportedAreaFraction":round(float((mask>0).mean()),5),"strongAreaFraction":round(float((mask==255).mean()),5),
            "holdout":validation,"relativeColorRampY":[round(float(lo),3),round(float(hi),3)],"displaySmoothing":"1.5-pixel Gaussian normalized by ordinal support, masked back to original coverage; no metre contours; raw saved estimate unchanged"}
    if calibration is not None:report["standingCalibration"]=calibration
    if region=="livonia":report["livoniaReferenceCheck"]=livonia_check(root,points)
    (output/(stem+".json")).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(region, json.dumps({k:report[k] for k in ("rawCount","usedCount","rejectedLocalOutliers","supportedAreaFraction","strongAreaFraction","holdout")},ensure_ascii=False))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir",type=Path,required=True,help="Pinned official cluster files + GitHub recursive tree.json; elevation.tga for Livonia")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--regions",nargs="+",choices=REGIONS,default=list(REGIONS))
    p.add_argument("--pixels",type=int,default=1024,choices=[256,512,1024,2048])
    p.add_argument("--calibrated-standing",action="store_true",help="Optionally add validated regional class-offset estimates for Chernarus/Nasdara only; others remain conservative")
    a=p.parse_args()
    for region in a.regions:build(a.source_dir,a.output,region,a.pixels,a.calibrated_standing)
