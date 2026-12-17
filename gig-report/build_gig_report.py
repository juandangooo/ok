import json,re,collections
from datetime import datetime,date
from openpyxl import Workbook
from openpyxl.styles import PatternFill,Font,Alignment,Border,Side
from openpyxl.chart import BarChart,Reference
from openpyxl.utils import get_column_letter
T='/root/.claude/projects/-home-user-ok/81bf9a1f-3a12-5942-878c-a30ab4631174/tool-results/'
ev=[]
for f in ['mcp-Google_Calendar-list_events-1797516667189-vefxha.txt','mcp-Google_Calendar-list_events-1797516676458-v8c1ky.txt']:
  ev+=json.load(open(T+f))['events']
dec=json.load(open(T+'toolu_01JTj6rXgLMv39sB9nvJWwwM.txt'))['events']
ev=[e for e in ev if (e['start'].get('dateTime') or e['start'].get('date'))<'2026-11-26']
jfk=[('2026-11-28T07:00:00-05:00','2026-11-28T18:00:00-05:00'),('2026-11-29T10:00:00-05:00','2026-11-29T14:00:00-05:00'),('2026-11-30T14:00:00-05:00','2026-11-30T22:00:00-05:00')]
for s,e in jfk: ev.append({'summary':'JFK T6 Event','start':{'dateTime':s},'end':{'dateTime':e},'location':'John F. Kennedy International Airport','attendees':[]})
ev+=dec
skip=re.compile(r'office|shop/|shop is closed|shop closed|equip\.? (rental|pick-?up)|dinner|pay ?day|meeting|cancel|C̶|c̶|vacation|day off|dark day|picking up|pick up|van ',re.I)
names={'henry@intheoryproduction.com':'Henry','janslezka@gmail.com':'Jan','chris.ortiz.nj@gmail.com':'Chris Ortiz','juliajuan523@gmail.com':'Julia','dan.andrescastaneda@gmail.com':'Dan','jarrod@hellhoundaudio.com':'Jarrod','michellelferina@gmail.com':'Shelly','johanna@hellhoundaudio.com':'Johanna','hunter12pugh@gmail.com':'Hunter','chris@cmtsoundsystems.com':'Chris (CMT)','jukeproductions@gmail.com':'Juke Productions','juan@hellhoundaudio.com':'Juan','willsenedzuk@gmail.com':'Will','fern@hellhoundaudio.com':'Fernando'}
def clean(s):
  s=s.replace('✅','').strip()
  s=re.sub(r'\s*\((Techs?|Tech):?\s*\d+\s*of\s*\d+\)','',s,flags=re.I)
  return re.sub(r'\s+',' ',s.replace(' • ',' - ')).strip()
def group(s):
  g=re.sub(r'\(.*?\)|\s[-:•].*$|load.?(in|out)|show day|setup day|set ?up|rehearsal|day \d+','',s,flags=re.I)
  return re.sub(r'\s+',' ',g).strip(' -:').title() or s
rows=[];seen=set()
for e in ev:
  s=e.get('summary','').strip()
  if not s or skip.search(s): continue
  st=e['start'].get('dateTime') or e['start'].get('date')
  if not st.startswith('2026'): continue
  allday='date' in e['start'] and 'dateTime' not in e['start']
  key=(st,s)
  if key in seen: continue
  seen.add(key)
  d=date.fromisoformat(st[:10])
  if allday: start=end='All day';hrs=None
  else:
    a=datetime.fromisoformat(st);b=datetime.fromisoformat(e['end']['dateTime'])
    start=a.strftime('%-I:%M %p');end=b.strftime('%-I:%M %p') if b.date()==a.date() else b.strftime('%a %-m/%-d %-I:%M %p')
    hrs=round((b-a).total_seconds()/3600,1)
  crew=[names.get(x['email'],x['email'].split('@')[0]) for x in e.get('attendees',[]) if not x.get('organizer') and x['email']!='fern@hellhoundaudio.com']
  if 'metlife' in s.lower(): crew=['Fernando']
  c=clean(s)
  rows.append(dict(date=d,gig=c,group=group(c),venue=(e.get('location') or '').split(',')[0],start=start,end=end,hrs=hrs,crew=', '.join(crew),n=len(crew),status='Done' if d<date(2026,12,17) else 'Booked'))
rows.sort(key=lambda r:(r['date'],r['start']))
print(len(rows),len({(r['date'].month,r['group']) for r in rows}),len({r['group'] for r in rows}))
M=['January','February','March','April','May','June','July','August','September','October','November','December']
colors=['DCE9F7','FDE2D0','E2F0D9','FFF2CC','EADCF4','D9F2F0','FCE4EC','E7E6E6','DDEBF7','FBE5D6','E2EFDA','F4CCCC']
dark=['2E75B6','C55A11','548235','BF8F00','7030A0','0E8A7E','C2185B','595959','1F4E79','843C0C','375623','990000']
thin=Side(style='thin',color='BFBFBF')
wb=Workbook()
# Summary
sm=wb.active;sm.title='Summary'
sm['A1']='Hellhound Audio - Gigs 2026';sm['A1'].font=Font(size=18,bold=True)
sm['A2']='Source: Hellhound Audio Jobs calendar, Jan 1 - Dec 31, 2026 (Dec 17-31 = booked). Excludes office/shop shifts, rentals, pay days, meetings, cancelled.';sm['A2'].font=Font(italic=True,color='666666')
hdr=['Month','Gig days','Separate gigs','Hours on site','Crew-days','Busiest day','% of year']
for i,h in enumerate(hdr,1):
  c=sm.cell(4,i,h);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='262626');c.alignment=Alignment(horizontal='center')
tot_days=len(rows)
for m in range(12):
  rr=[r for r in rows if r['date'].month==m+1]
  days=len(rr);gigs=len({r['group'] for r in rr});hrs=sum(r['hrs'] or 0 for r in rr);crew=sum(r['n'] for r in rr)
  bd=collections.Counter(r['date'] for r in rr).most_common(1)
  vals=[M[m],days,gigs,round(hrs),crew,(bd[0][0].strftime('%b %-d')+f' ({bd[0][1]})') if bd else '',days/tot_days]
  for i,v in enumerate(vals,1):
    c=sm.cell(5+m,i,v);c.fill=PatternFill('solid',fgColor=colors[m]);c.border=Border(top=thin,bottom=thin)
    if i==1:c.font=Font(bold=True,color=dark[m])
    if i==7:c.number_format='0.0%'
    if i>1:c.alignment=Alignment(horizontal='center')
r=17
sm.cell(r,1,'TOTAL').font=Font(bold=True)
for i,col in [(2,'B'),(3,'C'),(4,'D'),(5,'E')]:
  c=sm.cell(r,i,f'=SUM({col}5:{col}16)');c.font=Font(bold=True);c.alignment=Alignment(horizontal='center')
sm.cell(r,7,'=SUM(G5:G16)').number_format='0.0%'
for i in range(1,8): sm.cell(r,i).border=Border(top=Side(style='medium'))
sm['A19']='Average gig days per month';sm['B19']='=ROUND(B17/12,1)'
sm['A20']='Average gig days per week';sm['B20']='=ROUND(B17/52,1)'
sm['A21']='Busiest month';sm['B21']=M[max(range(12),key=lambda m:sum(1 for x in rows if x['date'].month==m+1))]
sm['A22']='Slowest month';sm['B22']=M[min(range(12),key=lambda m:sum(1 for x in rows if x['date'].month==m+1))]
for a in ['A19','A20','A21','A22']: sm[a].font=Font(bold=True)
sm['A23']='"Separate gigs" groups multi-day jobs (load-in, show days, load-out) by name within each month; the yearly total adds months, so a job spanning two months counts in both.';sm['A23'].font=Font(italic=True,size=9,color='666666')
for col,w in zip('ABCDEFG',[16,11,14,14,11,16,11]): sm.column_dimensions[col].width=w
ch=BarChart();ch.title='Gig days by month';ch.y_axis.title='Gig days';ch.height=8;ch.width=18;ch.legend=None
ch.add_data(Reference(sm,min_col=2,min_row=4,max_row=16),titles_from_data=True);ch.set_categories(Reference(sm,min_col=1,min_row=5,max_row=16))
sm.add_chart(ch,'I4')
# All gigs
ws=wb.create_sheet('All Gigs')
cols=['#','Date','Day','Month','Gig','Job (grouped)','Venue','Start','End','Hours','Crew #','Crew','Status']
for i,h in enumerate(cols,1):
  c=ws.cell(1,i,h);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='262626')
ws.freeze_panes='A2'
row=2;n=0
for m in range(12):
  rr=[r for r in rows if r['date'].month==m+1]
  if not rr: continue
  c=ws.cell(row,1,f'{M[m].upper()}  -  {len(rr)} gig days, {len({r["group"] for r in rr})} separate gigs, {round(sum(r["hrs"] or 0 for r in rr))} hrs')
  c.font=Font(bold=True,color='FFFFFF',size=12)
  for i in range(1,len(cols)+1): ws.cell(row,i).fill=PatternFill('solid',fgColor=dark[m])
  row+=1
  for r in rr:
    n+=1
    vals=[n,r['date'],r['date'].strftime('%a'),M[m],r['gig'],r['group'],r['venue'],r['start'],r['end'],r['hrs'],r['n'],r['crew'],r['status']]
    for i,v in enumerate(vals,1):
      c=ws.cell(row,i,v);c.fill=PatternFill('solid',fgColor=colors[m]);c.border=Border(bottom=thin)
      if i==2:c.number_format='mm/dd/yyyy'
    row+=1
for col,w in zip(range(1,14),[5,11,5,11,42,30,32,10,18,7,7,34,8]): ws.column_dimensions[get_column_letter(col)].width=w
ws.auto_filter.ref=f'A1:M{row-1}'
# Raw data (flat, for pivots)
rd=wb.create_sheet('Data')
rc=['Date','Month #','Month','Week #','Day','Gig','Job (grouped)','Venue','Start','End','Hours','Crew #','Crew','Status']
rd.append(rc)
for c in rd[1]: c.font=Font(bold=True)
for r in rows:
  rd.append([r['date'],r['date'].month,M[r['date'].month-1],r['date'].isocalendar()[1],r['date'].strftime('%a'),r['gig'],r['group'],r['venue'],r['start'],r['end'],r['hrs'],r['n'],r['crew'],r['status']])
for c in rd['A'][1:]: c.number_format='mm/dd/yyyy'
rd.freeze_panes='A2';rd.auto_filter.ref=f'A1:N{len(rows)+1}'
for col,w in zip(range(1,15),[11,8,11,7,5,42,30,32,10,18,7,7,34,8]): rd.column_dimensions[get_column_letter(col)].width=w
wb.save('/home/user/ok/gig-report/Hellhound-Gigs-2026.xlsx')
for m in range(12):
  rr=[r for r in rows if r['date'].month==m+1];print(M[m],len(rr),len({r['group'] for r in rr}),round(sum(r['hrs'] or 0 for r in rr)))
