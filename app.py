from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timezone, timedelta
from io import BytesIO
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import os, json, base64, re, html, unicodedata, sqlite3, secrets, time, threading, hmac, hashlib
from contextlib import closing
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
import fitz
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
VN=timezone(timedelta(hours=7))
for folder,prefix in [(Path(os.getenv('FONT_DIR','/usr/share/fonts/truetype/liberation')),'LiberationSerif-'),(Path('C:/Windows/Fonts'),'times')]:
    names=[prefix+s+'.ttf' for s in (['Regular','Bold','Italic','BoldItalic'] if prefix!='times' else ['','bd','i','bi'])]
    if all((folder/n).exists() for n in names):
        for face,n in zip(['Serif','SerifB','SerifI','SerifBI'],names): pdfmetrics.registerFont(TTFont(face,str(folder/n)))
        break
else: raise RuntimeError('Cần cài Liberation Serif hoặc Times New Roman; xem README.')
pdfmetrics.registerFontFamily('Serif',normal='Serif',bold='SerifB',italic='SerifI',boldItalic='SerifBI')
def esc(x): return html.escape(str(x)).replace('\n','<br/>')
def p(s, size=11, align=0, font='Serif', color=colors.black, indent=0):
    return Paragraph(s,ParagraphStyle('p',fontName=font,fontSize=size,leading=size*1.32,alignment=align,textColor=color,splitLongWords=1,leftIndent=indent))
def canonical_club_code(value):
    value = str(value or '').strip()
    m = re.fullmatch(r'CLB[\s_]*(\d+)', value, re.I)
    return 'CLB_' + m.group(1).zfill(5) if m else value

def load_clubs():
    clubs = json.loads((ROOT/'clubs.json').read_text(encoding='utf-8'))
    return [dict(c, code=canonical_club_code(c.get('code'))) for c in clubs]
def units():
    from collections import Counter
    counts=Counter(c.get('association','').strip() for c in load_clubs() if c.get('association','').strip())
    return [{'name':n,'count':counts[n]} for n in sorted(counts,key=str.casefold)]
def unit_heading(unit):
    name=unicodedata.normalize('NFC', unit.strip())
    match=re.fullmatch(r'(.*?Taekwondo|Liên đoàn Võ thuật)\s+(.+)', name, re.IGNORECASE)
    if not match:
        return esc(name.upper())
    org, place=match.groups()
    if not re.match(r'^(tỉnh|thành phố)\s', place, re.IGNORECASE):
        if place.casefold() in {'hải phòng','hà nội','hồ chí minh','đà nẵng','cần thơ','huế'}:
            place='Thành phố '+place
        elif place.casefold() not in {'việt nam','cand','quân đội'}:
            place='Tỉnh '+place
    return esc(org.upper())+'<br/>'+esc(place.upper())
RATINGS = ("Rất yếu", "Trung bình - Yếu", "Trung bình", "Trung bình - Khá", "Khá", "Khá - Tốt", "Tốt")
def create_pdf(d):
    for key in ("organizationRating", "expertiseRating"):
        if d.get(key) not in RATINGS: raise ValueError("Vui lòng chọn mức đánh giá hợp lệ.")
    unit=d.get('association','')
    if unit not in {u['name'] for u in units()}: raise ValueError('Vui lòng chọn đơn vị giám sát hợp lệ.')
    if 'clubs' in d:
        clubs=d['clubs']
        if not isinstance(clubs,list) or not clubs or any(not isinstance(c,dict) or not isinstance(c.get('name'),str) or not c['name'].strip() or not isinstance(c.get('code'),str) for c in clubs): raise ValueError('Thông tin CLB không hợp lệ.')
        d=dict(d,code=', '.join(canonical_club_code(c['code']) or '—' for c in clubs),club=', '.join(c['name'].strip() for c in clubs))
    date=datetime.fromisoformat(d['date']); end=datetime.fromisoformat(d['closed_at']).astimezone(VN)
    if not d['club'].strip() or not d['location'].strip() or not d['supervisor'].strip() or not d['judges'] or not all(j.strip() for j in d['judges']): raise ValueError('Thiếu thông tin bắt buộc.')
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',d['start']): raise ValueError('Giờ bắt đầu không hợp lệ.')
    if len(d['rows'])!=9: raise ValueError('Bảng phải có 9 cấp đai.')
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=34,rightMargin=34,topMargin=30,bottomMargin=30)
    w=A4[0]-68; story=[]
    header=Table([[p('<b>'+unit_heading(unit)+'</b>',10,1),p('<b>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM<br/>Độc lập – Tự do – Hạnh phúc</b>',10,1)]],colWidths=[w*.43,w*.57]); header.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0)])); story += [header,Spacer(1,14),p('<b>BIÊN BẢN GIÁM SÁT<br/>KỲ THI THĂNG CẤP ĐAI MÔN TAEKWONDO</b>',14,1),Spacer(1,5),p(f'<b>QUÝ:</b> {((date.month-1)//3)+1} - {date.year} &nbsp;&nbsp;&nbsp;&nbsp; <b>NGÀY:</b> {date:%d / %m / %Y}',11,1),Spacer(1,10)]
    totals=[0]*4; rows=[]; seen_codes={}
    for i,r in enumerate(d['rows']):
        n,a,f=[r[k] for k in ('quantity','absent','failed')]
        if any(type(v)!=int or v<0 for v in (n,a,f)) or a+f>n: raise ValueError(f'Số lượng cấp {9-i} không hợp lệ.')
        for k,count in [('absentCodes',a),('failedCodes',f)]:
            if len(r[k])!=count or any(not str(v).strip() for v in r[k]): raise ValueError(f'Thiếu mã ghi chú cấp {9-i}.')
        for k,label in [('absentCodes','Vắng'),('failedCodes','Không đạt')]:
            for value in r[k]:
                code=str(value).strip().upper()
                where=f'{label} cấp {9-i}'
                if code in seen_codes: raise ValueError(f'Trùng số báo danh / mã HV: {code} ({seen_codes[code]}; {where}). Vui lòng kiểm tra.')
                seen_codes[code]=where
        vals=[n,a,f,n-a-f]; totals=[x+y for x,y in zip(totals,vals)]
        notes=[]
        for label,key,c in [('Vắng:','absentCodes','#0000dd'),('Không đạt:','failedCodes','#dd0000')]:
            if r[key]: notes.append(p('<b>'+label+'</b> '+esc(', '.join(r[key])),10,color=colors.HexColor(c)))
        rows.append([p(str(9-i),12,1)]+[p(str(v) if v else '',12,1) for v in vals]+[notes or ''])
    endlabel=end.strftime('%H:%M')+(f' ({end:%d/%m/%Y})' if end.date()!=date.date() else '')
    for label,value in [('Mã CLB:',d['code']),('Tên CLB:',d['club']),('Địa điểm thi:',d['location']),('Thời gian:',f"từ {d['start']} đến {endlabel}"),('Tổng số:',str(totals[0]))]: story.append(p(f'<b>{label}</b> {esc(value)}'))
    story += [Spacer(1,7),p('<b>I. Giám khảo:</b>')]+[p(f'{i+1}. {esc(j)}',indent=14) for i,j in enumerate(d['judges'])]
    story += [Spacer(1,7),p('<b>II. Nhận xét, đánh giá:</b>'),p('<b>1. Công tác tổ chức:</b> '+esc(d['organizationRating']),indent=14),*([p('- '+esc(d['organization']),indent=28)] if d['organization'].strip() else []),p('<b>2. Chuyên môn:</b> '+esc(d['expertiseRating']),indent=14),*([p('- '+esc(d['expertise']),indent=28)] if d['expertise'].strip() else []),Spacer(1,7),p('<b>III. Kết quả kỳ thi</b>'),Spacer(1,5)]
    headings=['CẤP ĐAI<br/>DỰ THI','SỐ<br/>LƯỢNG','VẮNG','KHÔNG<br/>ĐẠT','ĐẠT','GHI CHÚ']; table=Table([[p('<b>'+s+'</b>',10,1) for s in headings]]+rows+[[p('<b>Tổng</b>',12,1)]+[p(f'<b>{v}</b>',12,1) for v in totals]+['']],colWidths=[58,56,50,61,48,w-273],repeatRows=1); table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.5,colors.black),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#cccccc')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)])); story.append(table)
    sign=[p(f'{"TP.HCM, ngày" if unit == "Liên đoàn Taekwondo Thành phố Hồ Chí Minh" else "Ngày"} {end.day} tháng {end.month} năm {end.year}',11,1),p('<b>GIÁM SÁT KỲ THI</b>',11,1),p('<i>(Ký, ghi rõ họ tên)</i>',10,1)]
    if d.get('signature'):
        raw=base64.b64decode(d['signature'].split(',',1)[1]); im=PILImage.open(BytesIO(raw)); im.thumbnail((1200,700)); b=BytesIO(); im.convert('RGBA').save(b,format='PNG'); b.seek(0); sign.append(Image(b,width=min(115,57*im.width/im.height),height=min(57,115*im.height/im.width),hAlign='CENTER'))
    else: sign.append(Spacer(1,43))
    sign.append(p('<b><i>'+esc(d['supervisor'])+'</i></b>',11,1)); st=Table([['',v] for v in sign],colWidths=[w*.50,w*.50]); st.setStyle(TableStyle([('ALIGN',(1,0),(1,-1),'CENTER'),('VALIGN',(1,0),(1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),0)])); story += [Spacer(1,10),KeepTogether([st])]; doc.build(story); return buf.getvalue()
# Temporary report archive. PDF and metadata are stored atomically in SQLite.
HISTORY_DIR=Path(os.getenv('HISTORY_DIR',str(ROOT/'history'))).resolve()
HISTORY_DIR.mkdir(mode=0o700,parents=True,exist_ok=True)
HISTORY_DB=HISTORY_DIR/'history.db'
RETENTION=72*3600

def history_db():
    conn=sqlite3.connect(HISTORY_DB,timeout=20)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA secure_delete=ON')
    return conn

def read_pdf_totals(pdf,total):
    try:
        with fitz.open(stream=pdf,filetype='pdf') as doc:
            for page in doc:
                text=page.get_text()
                for m in re.finditer(r'(?m)^Tổng[ \t]*\n[ \t]*(\d+)[ \t]*\n[ \t]*(\d+)[ \t]*\n[ \t]*(\d+)[ \t]*\n[ \t]*(\d+)[ \t]*(?:\n|$)',text):
                    n,a,f,passed=map(int,m.groups())
                    if n==total and a+f+passed==n:
                        return a,f,passed
    except Exception:
        pass
    return None

def read_pdf_judges(pdf):
    try:
        with fitz.open(stream=pdf,filetype='pdf') as doc:
            text='\n'.join(page.get_text() for page in doc)
        section=re.search(r'(?m)^I\. Giám khảo:\s*\n(.*?)^II\. Nhận xét, đánh giá:',text,re.S|re.M)
        if section:
            names=[re.sub(r'\s+',' ',v).strip() for v in re.split(r'(?m)^\s*\d+\.\s+',section.group(1)) if v.strip()]
            if names: return json.dumps(names,ensure_ascii=False)
    except Exception:
        pass
    return None

def init_history():
    with closing(history_db()) as c, c:
        c.execute('CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY, created REAL NOT NULL, expires REAL NOT NULL, association TEXT NOT NULL, codes TEXT NOT NULL, clubs TEXT NOT NULL, supervisor TEXT NOT NULL, exam_date TEXT NOT NULL, total INTEGER NOT NULL, filename TEXT NOT NULL, pdf BLOB NOT NULL)')
        c.execute('CREATE INDEX IF NOT EXISTS reports_expiry ON reports(expires)')
        existing={row['name'] for row in c.execute('PRAGMA table_info(reports)')}
        for column in ('absent','failed','passed'):
            if column not in existing:
                c.execute(f'ALTER TABLE reports ADD COLUMN {column} INTEGER')
        if 'key_hash' not in existing:
            c.execute('ALTER TABLE reports ADD COLUMN key_hash TEXT')
        c.execute('CREATE TABLE IF NOT EXISTS report_attempts(id TEXT PRIMARY KEY, count INTEGER NOT NULL, reset_at REAL NOT NULL)')
        if 'judges' not in existing:
            c.execute('ALTER TABLE reports ADD COLUMN judges TEXT')
        for row in c.execute('SELECT id,pdf FROM reports WHERE expires>? AND judges IS NULL',(time.time(),)).fetchall():
            judges=read_pdf_judges(row['pdf'])
            if judges is not None:
                c.execute('UPDATE reports SET judges=? WHERE id=?',(judges,row['id']))
        # Old reports have only total in metadata. Recover counts from the original PDF.
        for row in c.execute('SELECT id,total,pdf FROM reports WHERE expires>? AND (absent IS NULL OR failed IS NULL OR passed IS NULL)',(time.time(),)).fetchall():
            counts=read_pdf_totals(row['pdf'],row['total'])
            if counts is not None:
                c.execute('UPDATE reports SET absent=?,failed=?,passed=? WHERE id=?',(*counts,row['id']))


def cleanup_history():
    with closing(history_db()) as c, c:
        c.execute('DELETE FROM reports WHERE expires<=?',(time.time(),))
        c.execute('DELETE FROM report_attempts WHERE reset_at<=? OR id NOT IN (SELECT id FROM reports)',(time.time(),))

def cleanup_loop():
    while True:
        try: cleanup_history()
        except Exception as e: print('History cleanup:',e,flush=True)
        time.sleep(60)

def report_filename(d):
    names=[]
    for club in d.get('clubs',[]):
        raw=canonical_club_code(club['code']) or club['name'].strip() or 'CLB'
        raw=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',raw)
        raw=re.sub(r'\s+','_',raw)
        raw=re.sub(r'^CLB_*','CLB_',raw,flags=re.I)
        names.append(re.sub(r'_+','_',raw).rstrip('. '))
    if not names: names=['CLB']
    return 'Biên bản giám sát '+', '.join(names)+' - '+datetime.fromisoformat(d['date']).strftime('%d-%m-%Y')+'.pdf'

PASSWORD_ITERATIONS=600_000
PASSWORD_MIN=8
def valid_recovery_key(key):
    return isinstance(key,str) and re.fullmatch(r'[!-~]{8,64}',key) is not None

def valid_new_password(key):
    return bool(valid_recovery_key(key) and re.search(r'[A-Za-z]',key) and re.search(r'[0-9]',key))

def key_digest(key):
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac('sha256',key.encode('ascii'),salt,PASSWORD_ITERATIONS)
    return f'pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}'

def key_matches(stored,key):
    if not stored or not valid_recovery_key(key): return False
    if re.fullmatch(r'[0-9a-f]{64}',stored):
        # Compatible with previously issued random keys.
        return bool(re.fullmatch(r'[A-Za-z0-9_-]{32}',key) and hmac.compare_digest(stored,hashlib.sha256(key.encode('ascii')).hexdigest()))
    try:
        algorithm,iterations,salt,digest=stored.split('$')
        if algorithm!='pbkdf2_sha256' or int(iterations)!=PASSWORD_ITERATIONS: return False
        actual=hashlib.pbkdf2_hmac('sha256',key.encode('ascii'),bytes.fromhex(salt),int(iterations)).hex()
        return hmac.compare_digest(digest,actual)
    except (ValueError,TypeError): return False

VERIFY_SLOTS=threading.BoundedSemaphore(4)

def authorize_report(rid,stored,key):
    if not stored or not valid_recovery_key(key): return 403
    if not VERIFY_SLOTS.acquire(blocking=False): return 429
    try:
        # Shared counter across GET and retry-commit, persisted across process restarts.
        now=time.time()
        with closing(history_db()) as c,c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT count,reset_at FROM report_attempts WHERE id=?',(rid,)).fetchone()
            if row and row['reset_at']>now:
                if row['count']>=5: return 429
                c.execute('UPDATE report_attempts SET count=count+1 WHERE id=?',(rid,))
            else:
                c.execute('INSERT OR REPLACE INTO report_attempts VALUES(?,?,?)',(rid,1,now+300))
        if not key_matches(stored,key): return 403
        with closing(history_db()) as c,c:
            c.execute('DELETE FROM report_attempts WHERE id=?',(rid,))
        return 200
    finally: VERIFY_SLOTS.release()

def access_error(status):
    return 'Thử quá nhiều lần hoặc máy chủ đang bận. Vui lòng thử lại sau ít phút (tối đa 5 phút).' if status==429 else 'Mật khẩu hoặc mã khôi phục không đúng. Vui lòng kiểm tra lại.'

def save_history(d,pdf,rid,key):
    closed=datetime.fromisoformat(d['closed_at']).timestamp(); expires=closed+RETENTION
    with closing(history_db()) as c,c:
        total=sum(r['quantity'] for r in d['rows'])
        absent=sum(r['absent'] for r in d['rows'])
        failed=sum(r['failed'] for r in d['rows'])
        cursor=c.execute('INSERT OR IGNORE INTO reports(id,created,expires,association,codes,clubs,supervisor,exam_date,total,filename,pdf,absent,failed,passed,judges,key_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(rid,closed,expires,d['association'],d['code'],d['club'],d['supervisor'],d['date'],total,report_filename(d),pdf,absent,failed,total-absent-failed,json.dumps(d['judges'],ensure_ascii=False),key_digest(key)))
    return cursor.rowcount==1

def history_list():
    cleanup_history()
    with closing(history_db()) as c:
        return [dict(r) for r in c.execute('SELECT id,created,expires,association,codes,clubs,exam_date,total,filename,absent,failed,passed,CASE WHEN key_hash IS NULL THEN 0 ELSE 1 END AS recoverable FROM reports WHERE expires>? ORDER BY created DESC',(time.time(),))]

init_history()
OCR_LOCK=threading.Lock()

# V3.0: read-only VTF integration. Configure credentials issued by VTF.
class VTFNoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch_vtf(code):
    code=str(code).strip().upper()
    if not re.fullmatch(r'VTF_[0-9]+',code):
        raise ValueError('Mã điểm thi không hợp lệ (ví dụ VTF_989804).')
    base=os.getenv('VTF_API_URL','').strip().rstrip('/')
    key=os.getenv('VTF_API_KEY','').strip()
    token=os.getenv('VTF_ACCESS_TOKEN','').strip()
    if not base or not key:
        raise ValueError('Chưa cấu hình kết nối đọc VTF trên máy chủ. Cần VTF_API_URL và VTF_API_KEY được cấp phép.')
    u=urlsplit(base)
    if u.scheme!='https' or not u.hostname or not u.hostname.endswith('.supabase.co') or u.username or u.password or u.port not in (None,443) or u.query or u.fragment or u.path not in ('','/rest/v1/VTF_thicap'):
        raise ValueError('VTF_API_URL phải là HTTPS Supabase hoặc endpoint VTF_thicap được cấp phép.')
    endpoint=f'https://{u.hostname}/rest/v1/VTF_thicap'
    headers={'apikey':key,'Accept':'application/json','Prefer':'count=exact'}
    if token: headers['Authorization']='Bearer '+token
    elif key.startswith('eyJ'): headers['Authorization']='Bearer '+key
    result=[]; opener=build_opener(VTFNoRedirect())
    while True:
        query=urlencode({'select':'id,ma_diemthi,vtf_tid,sbd,dang_duthi,giam_khao,baithi,ketqua','ma_diemthi':'eq.'+code,'order':'id.asc','limit':500,'offset':len(result)})
        try:
            with opener.open(Request(endpoint+'?'+query,headers=headers,method='GET'),timeout=20) as response:
                raw=response.read(8_000_001)
                if len(raw)>8_000_000: raise ValueError('Phản hồi API quá lớn.')
                batch=json.loads(raw); content_range=response.headers.get('Content-Range','')
        except HTTPError as e:
            raise ValueError(f'API VTF trả HTTP {e.code}. Kiểm tra quyền đọc và cấu hình được cấp phép.') from None
        except URLError:
            raise ValueError('Không kết nối được API VTF.') from None
        if not isinstance(batch,list) or any(not isinstance(r,dict) or r.get('ma_diemthi')!=code for r in batch):
            raise ValueError('Dữ liệu API không đúng mã điểm thi.')
        result.extend(batch)
        total=content_range.rsplit('/',1)[-1]
        if not batch or (total.isdigit() and len(result)>=int(total)): break
        if len(result)>=10000: raise ValueError('Danh sách quá lớn; chưa nhập kết quả.')
    if total.isdigit() and len(result)!=int(total): raise ValueError('Danh sách API chưa đầy đủ.')
    if not result: raise ValueError('Không có dữ liệu hoặc tài khoản không có quyền đọc kỳ thi này.')
    return result

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control','no-store, max-age=0')
        super().end_headers()
    def do_HEAD(self):
        if self.path in ('/privacy','/privacy/','/privacy.html'):
            self.path='/privacy.html'; return super().do_HEAD()
        if self.path in ('/','/index.html','/logo.png'):
            if self.path=='/': self.path='/index.html'
            return super().do_HEAD()
        self.send_error(404)
    def do_GET(self):
        if self.path=='/api/history' or self.path.startswith('/api/history/'):
            if self.path=='/api/history': self.send_json(history_list()); return
            rid=self.path.rsplit('/',1)[-1]
            if not re.fullmatch(r'[0-9a-f]{32}',rid): self.send_error(404); return
            with closing(history_db()) as c:
                r=c.execute('SELECT pdf,filename,key_hash FROM reports WHERE id=? AND expires>?',(rid,time.time())).fetchone()
            if r is None: self.send_json({'error':'Biên bản không còn hoặc đã hết hạn.'},404); return
            status=authorize_report(rid,r['key_hash'],self.headers.get('X-Report-Key'))
            if status!=200:
                self.send_json({'error':access_error(status)},status); return
            self.send_response(200); self.send_header('Content-Type','application/pdf'); self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(r['filename'])); self.send_header('Content-Length',str(len(r['pdf']))); self.end_headers(); self.wfile.write(r['pdf']); return
        if self.path=='/api/units': self.send_json(units()); return
        if self.path=='/api/clubs': self.send_json([{k:c.get(k,'') for k in ('code','name','location','association')} for c in load_clubs()]); return
        if self.path in ('/privacy','/privacy/','/privacy.html'):
            self.path='/privacy.html'; return super().do_GET()
        if self.path=='/logo.png': return super().do_GET()
        if self.path in ('/','/index.html'): self.path='/index.html'; return super().do_GET()
        self.send_error(404)
    def send_json(self,obj,status=200):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        if self.path=='/api/vtf-import':
            # Local testing only; public deployment needs authenticated per-user access.
            if self.client_address[0] not in ('127.0.0.1','::1') or self.headers.get('Host','').split(':')[0] not in ('localhost','127.0.0.1'):
                self.send_json({'error':'Kết nối trực tiếp chỉ bật trên máy chủ localhost trong bản thử nghiệm.'},403); return
            try:
                length=int(self.headers['Content-Length'])
                if not 0<length<=4096: raise ValueError('Yêu cầu không hợp lệ.')
                d=json.loads(self.rfile.read(length))
                self.send_json({'records':fetch_vtf(d.get('code',''))})
            except Exception as e: self.send_json({'error':str(e)},400)
            return
        if self.path=='/api/ocr':
            try:
                from ocr_import import read_screenshot
                length=int(self.headers['Content-Length'])
                if not 0<length<=12_000_000: raise ValueError('Ảnh tối đa 12 MB.')
                with OCR_LOCK:
                    result=read_screenshot(self.rfile.read(length))
                self.send_json(result)
            except Exception as e: self.send_json({'error':str(e)},400)
            return
        if self.path not in ('/api/preview','/api/commit'): self.send_error(404); return
        try:
            length=int(self.headers['Content-Length']);
            if not 0<length<=8_000_000: raise ValueError('Dữ liệu quá lớn.')
            d=json.loads(self.rfile.read(length)); d['closed_at']=datetime.now(VN).isoformat(); rid=d.pop('preview_id',None); key=d.pop('recovery_key',None)
            if self.path=='/api/commit' and (not isinstance(rid,str) or not re.fullmatch(r'[0-9a-f]{32}',rid)): raise ValueError('Vui lòng xem trước biên bản.')
            committed=self.path=='/api/commit'
            expires=None
            saved=None
            if committed:
                with closing(history_db()) as c:
                    saved=c.execute('SELECT pdf,created,expires,key_hash FROM reports WHERE id=? AND expires>?',(rid,time.time())).fetchone()
                if saved is not None:
                    status=authorize_report(rid,saved['key_hash'],key)
                    if status!=200: self.send_json({'error':access_error(status)},status); return
                elif not valid_new_password(key):
                    raise ValueError('Mật khẩu cần 8–64 ký tự không dấu, có chữ và số, không có khoảng trắng.')
            if saved is None:
                pdf=create_pdf(d)
                if 'clubs' in d:
                    d['clubs']=[dict(c,code=canonical_club_code(c['code'])) for c in d['clubs']]
                    d['code']=', '.join(c['code'] or '—' for c in d['clubs'])
                    d['club']=', '.join(c['name'].strip() for c in d['clubs'])
                if committed:
                    inserted=save_history(d,pdf,rid,key)
                    with closing(history_db()) as c:
                        saved=c.execute('SELECT pdf,created,expires,key_hash FROM reports WHERE id=? AND expires>?',(rid,time.time())).fetchone()
                    if saved is None: self.send_json({'error':'Biên bản đã hết hạn.'},404); return
                    if not inserted:
                        status=authorize_report(rid,saved['key_hash'],key)
                        if status!=200: self.send_json({'error':access_error(status)},status); return
                else:
                    rid=secrets.token_hex(16)
            if committed:
                pdf=saved['pdf']; d['closed_at']=datetime.fromtimestamp(saved['created'],VN).isoformat(); expires=datetime.fromtimestamp(saved['expires'],VN).isoformat()
            with fitz.open(stream=pdf,filetype='pdf') as f: pages=[base64.b64encode(page.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).tobytes('png')).decode() for page in f]
            self.send_json({'pdf':base64.b64encode(pdf).decode(),'pages':pages,'closed_at':d['closed_at'],'preview_id':rid,'history_id':rid if committed else None,'expires_at':expires})
        except Exception as e: self.send_json({'error':str(e)},400)
if __name__=='__main__':
    port=int(os.getenv('PORT','8000')); print(f'App Giam sat V4.2: http://localhost:{port} | {ROOT}',flush=True); cleanup_history(); threading.Thread(target=cleanup_loop,daemon=True).start(); ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
