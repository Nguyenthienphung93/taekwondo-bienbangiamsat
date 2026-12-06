"""Local screenshot reader for the VTF ten-column table. No external service."""
import csv, io, os, re, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np

HEADER=['SBD','Mã VTF','Cấp dự thi','C.B Tấn','C.B Tay','C.B Chân','Bài quyền','Phản thế','Song đấu','Thể lực','Trạng thái']

def read_screenshot(raw):
    exe=os.getenv('TESSERACT_CMD') or shutil.which('tesseract')
    if not exe:
        p=Path('C:/Program Files/Tesseract-OCR/tesseract.exe')
        if p.exists(): exe=str(p)
    if not exe: raise ValueError('Chưa cài Tesseract OCR. Xem hướng dẫn cài đặt.')
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
    if im.width*im.height>20_000_000: raise ValueError('Ảnh quá lớn; tối đa 20 megapixel.')
    if im.width<700: raise ValueError('Ảnh quá nhỏ. Hãy chụp bảng đầy đủ theo chiều ngang.')
    arr=np.asarray(im); gray=np.asarray(im.convert('L')); h,w=gray.shape
    # Detect dark continuous table header, not browser toolbars.
    dark=(gray<100); candidates=[]
    for y in range(h):
        ids=np.flatnonzero(dark[y]);
        if len(ids)>w*.65 and ids[-1]-ids[0]>w*.8: candidates.append(y)
    bands=[]
    for y in candidates:
        if not bands or y>bands[-1][-1]+1: bands.append([y])
        else: bands[-1].append(y)
    bands=[b for b in bands if 14<=len(b)<=100]
    if not bands: raise ValueError('Không tìm thấy tiêu đề bảng. Chụp đủ cả 10 cột và hàng tiêu đề.')
    # OCR once, retaining coordinates; enlarge to improve small text.
    buf=io.BytesIO(); im.resize((w*2,h*2),Image.Resampling.LANCZOS).save(buf,format='PNG')
    proc=subprocess.run([exe,'stdin','stdout','-l','eng','--psm','11','tsv'],input=buf.getvalue(),capture_output=True,timeout=45)
    if proc.returncode: raise ValueError('Tesseract không đọc được ảnh: '+proc.stderr.decode(errors='replace')[:300])
    words=[]
    for d in csv.DictReader(io.StringIO(proc.stdout.decode('utf-8',errors='replace')),delimiter='\t'):
        if not d.get('text','').strip(): continue
        x,y,ww,hh=[int(d[k]) for k in ('left','top','width','height')]
        words.append(((x+ww/2)/2,(y+hh/2)/2,d['text'].strip(),float(d['conf'])))
    band=next((b for b in bands if any(t.upper() in ('SBD','VTF') and b[0]-8<=y<=b[-1]+8 for x,y,t,c in words)),None)
    if band is None:
        for b in bands:
            crop=ImageOps.invert(im.crop((0,b[0],w,b[-1]+1)).convert('L')).resize((w*2,len(b)*2))
            tmp=io.BytesIO(); crop.save(tmp,format='PNG')
            hp=subprocess.run([exe,'stdin','stdout','-l','eng','--psm','7'],input=tmp.getvalue(),capture_output=True,timeout=10)
            if re.search(r'SBD|VTF',hp.stdout.decode(errors='replace'),re.I): band=b; break
    if band is None: raise ValueError('Không xác minh được tiêu đề SBD/Mã VTF. Chụp lại rõ hơn.')
    top,bottom=band[0],band[-1]; ids=np.flatnonzero(dark[(top+bottom)//2]); left,right=int(ids[0]),int(ids[-1])+1
    # The VTF grid has 3 identity columns and 7 nearly equal score columns.
    # Detect separators in the header itself (light vertical rules).
    slab=gray[top+3:bottom-2,left:right]; sep=np.where((slab>115).mean(axis=0)>.75)[0]
    groups=[]
    for x in sep:
        if not groups or x>groups[-1][-1]+1: groups.append([x])
        else: groups[-1].append(x)
    edges=[left]+[left+int(np.mean(g)) for g in groups if 30<np.mean(g)<right-left-30 and len(g)<10]+[right]
    # Supervisor layout has a wide orange comment header, not a score column.
    rgb=arr[top+3:bottom-2,left:right].astype(int)
    orange=((rgb[:,:,0]>170)&(rgb[:,:,1]>65)&(rgb[:,:,1]<200)&(rgb[:,:,2]<100)).mean(axis=0)>.5
    ox=np.flatnonzero(orange)
    if len(ox)>30 and ox[-1]-ox[0]<w*.2:
        for x in (left+int(ox[0]),left+int(ox[-1])+1):
            if all(abs(x-e)>8 for e in edges): edges.append(x)
        edges.sort()
    if len(edges) not in (11,12): raise ValueError('Không xác định đủ cột. Hãy chụp nguyên bảng, không cuộn ngang.')
    score_start=4 if len(edges)==12 else 3
    if len(edges)==12 and not (len(ox)>30 and abs(left+int(ox[0])-edges[3])<12 and abs(left+int(ox[-1])+1-edges[4])<12): raise ValueError('Không xác minh được cột phụ Ý kiến GS.')
    # Anchor by SBD or VTF, not by score values.
    anchors=[]
    for x,y,t,c in words:
        if y<=bottom or not edges[0]<x<edges[1]: continue
        if re.fullmatch(r'\d{4,6}',t): anchors.append((y,t,c))
    anchors.sort(); result=[]; warnings=[]
    if not anchors: raise ValueError('Không đọc được SBD nào.')
    pitch=float(np.median(np.diff([a[0] for a in anchors]))) if len(anchors)>1 else 60
    if pitch<20: raise ValueError('Không xác định được hàng thí sinh.')
    # Blue belt labels can be too small for full-screen OCR. Read that column separately.
    belt_words=[]
    bx0,bx1=edges[2:4]
    col=im.crop((bx0,bottom+1,bx1,h)).convert('RGB')
    rgbcol=np.asarray(col).astype(int)
    blue=(rgbcol[:,:,2]>rgbcol[:,:,0]+22)&(rgbcol[:,:,2]>rgbcol[:,:,1]+8)
    if blue.any():
        mask=Image.fromarray(np.where(blue,0,255).astype('uint8')).resize((col.width*3,col.height*3),Image.Resampling.NEAREST)
        tmp=io.BytesIO(); mask.save(tmp,format='PNG')
        bp=subprocess.run([exe,'stdin','stdout','-l','eng','--psm','11','tsv'],input=tmp.getvalue(),capture_output=True,timeout=20)
        for d in csv.DictReader(io.StringIO(bp.stdout.decode('utf-8',errors='replace')),delimiter='\t'):
            t=d.get('text','').strip()
            if re.fullmatch(r'[1-9]',t) and float(d['conf'])>=45:
                belt_words.append((bottom+1+(int(d['top'])+int(d['height'])/2)/3,t))
    for y,s,conf in anchors:
        lo=max(bottom+1,int(y-pitch*.47)); hi=min(h,int(y+pitch*.47))
        cells=[]
        for j in range(len(edges)-1):
            cell=[(x,yy,t,c) for x,yy,t,c in words if edges[j]<x<edges[j+1] and lo<=yy<hi]
            cells.append(sorted(cell,key=lambda z:(z[1],z[0])))
        v=' '.join(t for x,yy,t,c in cells[1]); m=re.search(r'V\d{2}[-–]\d{6}',v,re.I)
        belt=' '.join(t for x,yy,t,c in cells[2]); bm=re.search(r'\b([1-9])\b',belt)
        belt_candidates={t for yy,t in belt_words if lo<=yy<hi}
        belt_value=bm.group(1) if bm else next(iter(belt_candidates)) if len(belt_candidates)==1 else '?'
        member=m.group().upper().replace('–','-') if m else '?'
        if member=='?' or belt_value=='?' or conf<45: warnings.append('SBD '+s+': kiểm tra mã VTF/cấp đai (có thể đọc thiếu).')
        if conf<45: s='?'+s
        scores=[]
        for j in range(score_start,score_start+7):
            numeric=[(t,c) for x,yy,t,c in cells[j] if re.fullmatch(r'\d{1,3}',t)]
            if len(numeric)==1 and numeric[0][1]>=45 and 10<=int(numeric[0][0])<=100: scores.append(numeric[0][0]); continue
            # An empty cell is accepted only when the central area contains no dark text.
            x0,x1=edges[j:j+2]; cx=(x0+x1)//2; half=int((x1-x0)*.19)
            crop=gray[max(lo,int(y-pitch*.25)):min(hi,int(y+pitch*.25)),cx-half:cx+half]
            ink=(crop<110).sum() if crop.size else 999
            scores.append('' if not cells[j] and ink<5 and hi-lo>=pitch*.8 else '?')
        status='Thi xong' if re.search(r'Thi\s*xong',v,re.I) else 'Đang thi' if re.search(r'Dang\s*thi',v,re.I) else ''
        result.append([s,member,belt_value,*scores,status])
    if not result: raise ValueError('Không đọc được hàng đầy đủ. '+ ' '.join(warnings))
    # Missing SBD anchors and cropped rows must be reviewed by supervisor.
    return {'rows':result,'warnings':warnings,'header':HEADER}
