"""DayZ CE area flags reader (independent Python implementation).

Binary format cross-checked against:
- https://github.com/BrokeAsh/dayz-map-overlay/blob/main/src/import/loot.rs
  (MIT/Apache-2.0 implementation; its usage offset is not used)
- https://pkg.go.dev/github.com/woozymasta/dzce@v0.4.0/areaflags
  (format documentation: marker after usage payload).
Official CE files confirm header marker positions. This module reads
already licensed area data, not game archives.
"""
import math
import mmap
import struct
TIERS=["Tier1","Tier2","Tier3","Tier4","Unique"]

class AreaFlags:
    """Official CE binary layout: header 5 uint32, usage words, tier width,
    tier payload. Rows increase northward (southwest origin)."""
    def __init__(self, path, world_size, usage_keys, source_tiers):
        self.file=path.open("rb")
        try:
            self.data=mmap.mmap(self.file.fileno(),0,access=mmap.ACCESS_READ)
            self.w,self.h,mw,mh,usage_width=struct.unpack_from("<5I",self.data)
            if not (1<=self.w<=8192 and 1<=self.h<=8192) or (mw,mh)!=(world_size,world_size) or usage_width!=32:
                raise ValueError(f"Unexpected area header {path}")
            self.size=world_size
            self.n=self.w*self.h
            self.usage_offset=20
            self.tier_marker_offset=self.usage_offset+4*self.n
            self.tier_width=struct.unpack_from("<I",self.data,self.tier_marker_offset)[0]
            self.tier_offset=self.tier_marker_offset+4
            if self.tier_width not in (4,8) or len(self.data)!=self.tier_offset+(self.n*self.tier_width+7)//8:
                raise ValueError(f"Unexpected tier payload {path}")
            if len(usage_keys)>32 or len(source_tiers)>self.tier_width or any(k not in TIERS for k in source_tiers):
                raise ValueError("Flag definitions don't match the encoded widths")
            self.usage_keys=usage_keys
            self.source_tiers=source_tiers
        except Exception:
            self.close()
            raise
    def close(self):
        if hasattr(self,"data"):self.data.close()
        self.file.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()
    def tier_image(self):
        """Raw encoded tier byte per cell, flipped from south to north."""
        from PIL import Image
        if self.tier_width==8:
            pixels=self.data[self.tier_offset:]
        else:
            packed=self.data[self.tier_offset:]
            out=bytearray(self.n)
            out[::2]=bytes(v&15 for v in packed)
            out[1::2]=bytes(v>>4 for v in packed[:self.n//2])
            pixels=bytes(out)
        return Image.frombytes("L",(self.w,self.h),pixels).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def at(self,x,z):
        if not (math.isfinite(x) and math.isfinite(z) and 0<=x<=self.size and 0<=z<=self.size):
            raise ValueError("Point outside the declared terrain")
        i=min(self.w-1,int(x/self.size*self.w))+self.w*min(self.h-1,int(z/self.size*self.h))
        usage=struct.unpack_from("<I",self.data,self.usage_offset+4*i)[0]
        if self.tier_width==8:tier=self.data[self.tier_offset+i]
        else:tier=(self.data[self.tier_offset+i//2]>>(4*(i%2)))&15
        if usage>>len(self.usage_keys) or tier>>len(self.source_tiers):raise ValueError("Unknown encoded flag")
        canonical=sum(1<<TIERS.index(k) for b,k in enumerate(self.source_tiers) if tier&(1<<b))
        return usage,canonical


TIER_COLORS = [("Tier1","#77aeca"),("Tier2","#f0d16a"),("Tier3","#f09450"),("Tier4","#e36472"),("Unique","#cf8bf4")]

def render_tiers(flags, dest):
    """Build the displayed Tier overlay from the same binary data used by lookup."""
    from PIL import Image
    raster=flags.tier_image()
    overlay=Image.new("RGBA",raster.size,(0,0,0,0))
    legend=[]
    for tier,color in TIER_COLORS:
        if tier not in flags.source_tiers:continue
        bit=1<<flags.source_tiers.index(tier)
        mask=raster.point(lambda value:255 if int(value)&bit else 0)
        if not mask.getbbox():continue
        overlay.paste(color+"ff",(0,0),mask)
        legend.append({"label":tier,"color":color})
    overlay.save(dest,lossless=True,method=6)
    return legend
