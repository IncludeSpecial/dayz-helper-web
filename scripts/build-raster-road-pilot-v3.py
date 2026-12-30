#!/usr/bin/env python3
"""Extend Chernarus visible source-road bands; v1/v2 assets remain unchanged.

Every path is a hand-reviewed narrow scan of the licensed pinned native raster,
not a surveyed centerline or a connected road network. In clearly visible dimmer
inland bands only, use a separately documented conservative contrast profile.
No extrapolation, interpolation across gaps, or water crossings.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
spec=importlib.util.spec_from_file_location('raster_v2',HERE/'build-raster-road-pilot-v2.py')
v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
v1=v2.v1
NATURAL=v2.NATURAL
V2_SHA='582dbbb1bea2a4ea0e18fd418106cb59b090d79430e5783d59ecc8c302ef0ff8'
# (scan axis, visually read native scan/cross guide, reviewed pixel box).
STRIPS={'west-edge-coast': ('column',
                     [(10, 1833),
                      (20, 1832),
                      (30, 1831),
                      (40, 1829),
                      (50, 1829),
                      (55, 1829),
                      (60, 1827),
                      (65, 1824),
                      (70, 1820),
                      (75, 1816),
                      (80, 1812),
                      (85, 1808),
                      (90, 1803),
                      (95, 1799),
                      (100, 1793),
                      (105, 1791),
                      (110, 1788),
                      (115, 1784),
                      (120, 1779),
                      (124, 1775)],
                     (0, 1770, 145, 1840)),
 'west-coastal-arc': ('column',
                      [(148, 1730),
                       (155, 1728),
                       (162, 1728),
                       (170, 1730),
                       (180, 1731),
                       (190, 1735),
                       (200, 1741),
                       (210, 1746),
                       (220, 1750),
                       (230, 1754),
                       (240, 1753),
                       (250, 1749),
                       (260, 1748),
                       (270, 1748),
                       (280, 1746),
                       (287, 1743),
                       (290, 1744)],
                      (142, 1718, 299, 1765)),
 'southeast-harbor-approach': ('column',
                               [(1500, 1612),
                                (1510, 1607),
                                (1520, 1601),
                                (1530, 1599),
                                (1540, 1596),
                                (1550, 1595),
                                (1560, 1592),
                                (1570, 1590),
                                (1580, 1588),
                                (1590, 1586),
                                (1600, 1584),
                                (1610, 1583),
                                (1620, 1582),
                                (1630, 1580)],
                               (1490, 1565, 1635, 1625)),
 'southeast-coast-steep': ('row',
                           [(1613, 1499),
                            (1620, 1492),
                            (1630, 1483),
                            (1640, 1475),
                            (1650, 1467),
                            (1660, 1461),
                            (1670, 1456),
                            (1680, 1452),
                            (1690, 1448),
                            (1700, 1444)],
                           (1435, 1605, 1510, 1710)),
 'northern-inland-approach': ('column',
                              [(1110, 346),
                               (1120, 346),
                               (1130, 344),
                               (1140, 340),
                               (1150, 335),
                               (1160, 331),
                               (1170, 326),
                               (1180, 322),
                               (1190, 314),
                               (1200, 306),
                               (1210, 298),
                               (1220, 287),
                               (1230, 277)],
                              (1098, 265, 1240, 357)),
 'western-inland-diagonal': ('column',
                             [(250, 511),
                              (260, 505),
                              (270, 498),
                              (280, 490),
                              (290, 482),
                              (300, 474),
                              (310, 466),
                              (320, 458),
                              (330, 450),
                              (340, 441),
                              (350, 432),
                              (360, 424),
                              (370, 415)],
                             (245, 410, 375, 520)),
 'south-city-bypass': ('column',
                       [(885, 1643),
                        (900, 1643),
                        (910, 1643),
                        (920, 1640),
                        (930, 1631),
                        (940, 1619),
                        (950, 1618),
                        (960, 1624),
                        (970, 1628),
                        (980, 1625),
                        (990, 1624),
                        (1000, 1625),
                        (1010, 1625),
                        (1020, 1626),
                        (1030, 1625),
                        (1040, 1624),
                        (1050, 1623),
                        (1060, 1624),
                        (1070, 1625),
                        (1080, 1627),
                        (1090, 1631),
                        (1100, 1635),
                        (1110, 1640),
                        (1120, 1644)],
                       (875, 1605, 1128, 1655)),
 'north-city-south-road': ('column',
                           [(1310, 414),
                            (1320, 404),
                            (1330, 399),
                            (1340, 395),
                            (1350, 392),
                            (1360, 389),
                            (1370, 389),
                            (1380, 389),
                            (1390, 391),
                            (1400, 392),
                            (1410, 392),
                            (1420, 391),
                            (1430, 390),
                            (1440, 390),
                            (1450, 391)],
                           (1300, 380, 1458, 425)),
 'central-road-west': ('column',
                       [(970, 1025),
                        (980, 1028),
                        (990, 1033),
                        (1000, 1041),
                        (1010, 1049),
                        (1020, 1060),
                        (1030, 1069),
                        (1040, 1075),
                        (1050, 1081),
                        (1060, 1086),
                        (1070, 1095),
                        (1080, 1106),
                        (1090, 1117),
                        (1100, 1124),
                        (1110, 1131)],
                       (957, 1015, 1118, 1135)),
 'west-edge-steep': ('row', [(1732, 145), (1740, 142), (1750, 139), (1760, 135), (1770, 130), (1774, 125)], (119, 1724, 151, 1781)),
 'west-coast-gap': ('column',
                    [(442, 1745),
                     (450, 1734),
                     (460, 1728),
                     (470, 1724),
                     (480, 1721),
                     (490, 1717),
                     (500, 1713),
                     (510, 1705),
                     (520, 1700),
                     (530, 1698),
                     (540, 1699),
                     (550, 1700),
                     (560, 1703),
                     (570, 1705),
                     (579, 1710)],
                    (437, 1690, 585, 1755)),
 'south-bay-east': ('row',
                    [(1658, 1121),
                     (1660, 1122),
                     (1670, 1133),
                     (1680, 1144),
                     (1690, 1147),
                     (1700, 1150),
                     (1710, 1155),
                     (1720, 1159),
                     (1730, 1164),
                     (1740, 1170)],
                    (1105, 1650, 1180, 1748)),
 'south-bay-slope': ('column',
                     [(1171, 1740),
                      (1180, 1743),
                      (1190, 1752),
                      (1200, 1759),
                      (1210, 1764),
                      (1220, 1768),
                      (1230, 1771),
                      (1240, 1773),
                      (1250, 1773),
                      (1260, 1775),
                      (1270, 1776),
                      (1280, 1776)],
                     (1166, 1734, 1288, 1786)),
 'central-road-lower': ('column',
                        [(1125, 1147),
                         (1135, 1158),
                         (1145, 1165),
                         (1155, 1175),
                         (1165, 1179),
                         (1175, 1184),
                         (1185, 1193),
                         (1195, 1199)],
                        (1118, 1130, 1203, 1203))}
DIM_STRIPS={'northern-inland-approach','north-city-south-road','central-road-west','central-road-lower'}
DIM_THRESHOLDS={'grayScoreMin':42,'sideContrastMin':9,'meanRgbMin':63,'channelSpreadMax':35,'maxColumnStep':1,'minRun':6}

def encode(data):
    return (json.dumps(data,separators=(',',':'),allow_nan=False)+'\n').encode()

def trace_dim(a,guide):
    # The dimmer asphalt-like strips are independently visually reviewed; this
    # alternative applies ONLY to their narrow, explicit guides. Same continuity
    # and local contrast on BOTH sides as v1; no weak/ambiguous points accepted.
    scores=v1.score_image(a);ys=np.arange(guide[0][0],guide[-1][0]+1)
    expected=np.interp(ys,*np.array(guide).T);spans=[];span=[]
    for y,x0 in zip(ys,expected):
        x=max(range(round(x0)-1,round(x0)+2),key=lambda col:scores[y,col]-.5*abs(col-x0))
        ctr=scores[y,x];left=(scores[y,x-3]+scores[y,x-2])/2;right=(scores[y,x+2]+scores[y,x+3])/2
        valid=ctr>=42 and min(ctr-left,ctr-right)>=9 and a[y,x].mean()>=63 and a[y,x].max()-a[y,x].min()<=35
        if not valid or (span and (y-span[-1][1]!=1 or abs(x-span[-1][0])>1)):
            if len(span)>=v1.MIN_RUN:spans.append(span)
            span=[]
        if valid:span.append([x,int(y)])
    if len(span)>=v1.MIN_RUN:spans.append(span)
    return spans

def trace_strips(a,water):
    for name,(axis,guide,box) in STRIPS.items():
        trace=trace_dim if name in DIM_STRIPS else v1.trace
        for chain in trace(a if axis=='row' else a.transpose(1,0,2),guide):
            if axis=='column':chain=[[y,x] for x,y in chain]
            for span in v2.split_water(chain,water):
                if not all(box[0]<=x<box[2] and box[1]<=y<box[3] for x,y in span):raise ValueError('Outside reviewed crop')
                yield name,span

def generate(im,water):
    original=v2.generate(im,water)
    if hashlib.sha256(encode(original)).hexdigest()!=V2_SHA:raise ValueError('v2 source regeneration mismatch')
    if hashlib.sha256((NATURAL/'chernarus-raster-road-pilot-v2.geojson').read_bytes()).hexdigest()!=V2_SHA:raise ValueError('v2 shipped asset mismatch')
    metadata=original['metadata'];features=original['features']
    count=metadata['spanCount'];points=metadata['sourcePixelCount']
    for name,chain in trace_strips(np.asarray(im,dtype=float),water):
        features.append({'type':'Feature','properties':{'id':f'pilot-{len(features)+1}','kind':'raster-traced-visible-road-band','reviewedStrip':name,
                         'sourcePixels':chain,'sourceResolutionM':v1.CELL,'approximate':True},
                         'geometry':{'type':'LineString','coordinates':[v1.world_point(p) for p in chain]}})
    all_points=[tuple(p) for f in features for p in f['properties']['sourcePixels']]
    if len(set(all_points))!=len(all_points):raise ValueError('Duplicate pixel across independent strips')
    if any(water[y,x] for x,y in all_points):raise ValueError('Classified water in native pixel footprint')
    metadata['reviewedStrips'].update({name:{'scanAxis':axis,'guide':g,'cropPixelBounds':crop,'contrastProfile':'dim-reviewed-inland' if name in DIM_STRIPS else 'standard'} for name,(axis,g,crop) in STRIPS.items()})
    metadata.update({'schema':'dayz-ce-raster-road-pilot-v3','baselineV2Sha256':V2_SHA,'baselineV2SpanCount':count,'baselineV2PixelCount':points,
                     'spanCount':len(features),'sourcePixelCount':len(all_points),'dimInlandThresholds':DIM_THRESHOLDS,
                     'method':'Manually reviewed narrow native RGB-band strips, standard or explicitly selected dim inland contrast profile; row/column scans; exclude any of four classified water cells; split at all rejected pixels'})
    return original

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path);p.add_argument('--output',type=Path,default=NATURAL/'chernarus-raster-road-pilot-v3.geojson');p.add_argument('--proof-dir',type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        source=args.source or Path(tmp)/'map.png'
        if not args.source:subprocess.run(['curl','-fLSs','--retry','2','-o',str(source),v1.SOURCE],check=True)
        im=v1.read_source(source);data=generate(im,v2.verified_water_mask())
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(encode(data))
        if args.proof_dir:v2.proof_images(im,data,args.proof_dir)
        print(data['metadata']['spanCount'],'independent spans',data['metadata']['sourcePixelCount'],'original pixel centres')
