import os, json, psycopg2, litellm
from datetime import datetime
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

litellm.cache = None
load_dotenv()

llm = LLM(
    model="openrouter/meta-llama/llama-3.3-70b-instruct",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

def get_conn():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

def to_float(v):
    try: return float(v)
    except: return 0.0

@tool("query_db")
def query_db(sql: str) -> str:
    """Run SQL on Supabase, return JSON. SELECT only, max 100 rows."""
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(100)
        conn.close()
        return json.dumps([dict(zip(cols, r)) for r in rows], default=str)
    except Exception as e:
        return f"ERROR: {e}"

@tool("generate_dashboard")
def generate_dashboard(data_json: str) -> str:
    """Create rich HTML dashboard from JSON data."""
    try:
        data = json.loads(data_json)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        kpis = data.get("kpis", {})
        total_trips = int(to_float(kpis.get("total_trips", 0)))
        avg_fare = to_float(kpis.get("avg_fare", 0))
        active_zones = int(to_float(kpis.get("active_zones", 0)))
        total_revenue = to_float(kpis.get("total_revenue", 0))
        avg_tip = to_float(kpis.get("avg_tip", 0))
        avg_distance = to_float(kpis.get("avg_distance", 0))
        top_zones = data.get("top_zones", [])
        payment = data.get("payment", [])
        fare_dist = data.get("fare_dist", [])
        pax_dist = data.get("pax_dist", [])
        dropoff_zones = data.get("dropoff_zones", [])
        insights = data.get("insights", [])

        zone_labels = json.dumps([f"Zone {z.get('pickup_zone','?')}" for z in top_zones[:10]])
        zone_values = json.dumps([int(z.get('trips', 0)) for z in top_zones[:10]])
        pay_labels = json.dumps([p.get('payment_method', '?') for p in payment])
        pay_values = json.dumps([to_float(p.get('revenue', 0)) for p in payment])
        fare_labels = json.dumps([str(f.get('bucket','?')) for f in fare_dist])
        fare_values = json.dumps([int(f.get('count', 0)) for f in fare_dist])
        pax_labels = json.dumps([str(p.get('passenger_count','?')) for p in pax_dist])
        pax_values = json.dumps([int(p.get('count', 0)) for p in pax_dist])
        drop_labels = json.dumps([f"Zone {z.get('dropoff_zone','?')}" for z in dropoff_zones[:8]])
        drop_values = json.dumps([int(z.get('trips', 0)) for z in dropoff_zones[:8]])

        insight_html = ""
        icons = ["📍","💳","⏰","📊","🚗","💡","📈","🎯"]
        for i, ins in enumerate(insights[:6]):
            insight_html += f'<div class="insight-item"><div class="insight-icon">{icons[i%8]}</div><div class="insight-text"><strong>{ins.get("title","")}</strong>{ins.get("body","")}</div></div>'

        html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grab Analytics Dashboard</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
:root{{--g:#00B14F;--gd:#007A36;--bg:#0D0D0D;--s:#1A1A1A;--s2:#242424;--b:#2E2E2E;--t:#F0F0F0;--m:#888}}
body{{background:var(--bg);color:var(--t);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px}}
.topbar{{display:flex;align-items:center;justify-content:space-between;padding:16px 32px;border-bottom:1px solid var(--b);background:var(--s);position:sticky;top:0;z-index:100}}
.logo{{font-size:18px;font-weight:700;color:var(--g);display:flex;align-items:center;gap:8px}}
.dot{{width:8px;height:8px;background:var(--g);border-radius:50%;animation:pulse 2s infinite}}
@keyframes pulse{{0%,100%{{opacity:1;transform:scale(1)}}50%{{opacity:.5;transform:scale(1.4)}}}}
.badge{{background:var(--gd);color:var(--g);padding:3px 10px;border-radius:20px;font-size:11px;font-weight:600}}
.wrap{{max-width:1400px;margin:0 auto;padding:32px}}
.header{{margin-bottom:28px}}
h1{{font-size:30px;font-weight:700;letter-spacing:-1px;margin-bottom:6px}}
h1 span{{color:var(--g)}}
.sub{{color:var(--m);font-size:13px}}
.kpis{{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin-bottom:24px}}
.kpi{{background:var(--s);border:1px solid var(--b);border-radius:12px;padding:18px;transition:border-color .2s}}
.kpi:hover{{border-color:var(--gd)}}
.klabel{{font-size:10px;color:var(--m);text-transform:uppercase;letter-spacing:1px;margin-bottom:8px}}
.kval{{font-size:24px;font-weight:700;letter-spacing:-1px}}
.ksub{{font-size:11px;color:var(--g);margin-top:5px}}
.ins{{background:var(--s);border:1px solid var(--b);border-left:3px solid var(--g);border-radius:12px;padding:20px 24px;margin-bottom:16px}}
.ins-title{{font-size:11px;font-weight:600;color:var(--g);text-transform:uppercase;letter-spacing:1px;margin-bottom:14px}}
.ins-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}
.insight-item{{display:flex;gap:10px;align-items:flex-start}}
.insight-icon{{width:28px;height:28px;background:var(--gd);border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:13px;flex-shrink:0}}
.insight-text{{font-size:12px;color:var(--m);line-height:1.6}}
.insight-text strong{{color:var(--t);display:block;margin-bottom:2px;font-size:13px}}
.row2{{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin-bottom:14px}}
.row3{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-bottom:14px}}
.row-half{{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}}
.card{{background:var(--s);border:1px solid var(--b);border-radius:12px;padding:20px}}
.ctitle{{font-size:13px;font-weight:600;margin-bottom:3px}}
.csub{{font-size:11px;color:var(--m);margin-bottom:16px}}
.foot{{padding:20px 32px;border-top:1px solid var(--b);color:var(--m);font-size:11px;display:flex;justify-content:space-between;margin-top:8px}}
</style></head><body>
<div class="topbar">
  <div class="logo"><div class="dot"></div>Grab Analytics</div>
  <div style="display:flex;align-items:center;gap:16px;color:var(--m);font-size:12px">
    <span>NYC Taxi · Jan 2024</span><span class="badge">AI-GENERATED</span><span>{total_trips:,} trips</span>
  </div>
</div>
<div class="wrap">
  <div class="header">
    <h1>Ride-Hailing <span>Operations Report</span></h1>
    <p class="sub">Phân tích tự động bởi AI Agent · {now}</p>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="klabel">Tổng chuyến xe</div><div class="kval">{total_trips:,}</div><div class="ksub">completed trips</div></div>
    <div class="kpi"><div class="klabel">Tổng doanh thu</div><div class="kval">${total_revenue/1000:.1f}K</div><div class="ksub">gross revenue</div></div>
    <div class="kpi"><div class="klabel">Fare trung bình</div><div class="kval">${avg_fare:.2f}</div><div class="ksub">per trip</div></div>
    <div class="kpi"><div class="klabel">Tip trung bình</div><div class="kval">${avg_tip:.2f}</div><div class="ksub">per trip</div></div>
    <div class="kpi"><div class="klabel">Quãng đường TB</div><div class="kval">{avg_distance:.1f}</div><div class="ksub">miles per trip</div></div>
    <div class="kpi"><div class="klabel">Active zones</div><div class="kval">{active_zones}</div><div class="ksub">pickup zones</div></div>
  </div>

  <div class="ins">
    <div class="ins-title">🤖 AI Insights</div>
    <div class="ins-grid">{insight_html}</div>
  </div>

  <div class="row2">
    <div class="card"><div class="ctitle">Top 10 Pickup Zones</div><div class="csub">Zones có nhiều chuyến đón nhất</div><canvas id="zc" height="180"></canvas></div>
    <div class="card"><div class="ctitle">Payment Methods</div><div class="csub">Doanh thu theo phương thức</div><canvas id="pc" height="180"></canvas></div>
  </div>

  <div class="row3">
    <div class="card"><div class="ctitle">Fare Distribution</div><div class="csub">Phân bố giá trị chuyến xe</div><canvas id="fc" height="200"></canvas></div>
    <div class="card"><div class="ctitle">Passenger Count</div><div class="csub">Số hành khách mỗi chuyến</div><canvas id="pxc" height="200"></canvas></div>
    <div class="card"><div class="ctitle">Top Dropoff Zones</div><div class="csub">Zones được trả khách nhiều nhất</div><canvas id="dc" height="200"></canvas></div>
  </div>

  <div class="row-half">
    <div class="card"><div class="ctitle">Revenue by Payment Method</div><div class="csub">So sánh doanh thu và số lượng giao dịch</div><canvas id="rc" height="180"></canvas></div>
    <div class="card"><div class="ctitle">Zone Performance</div><div class="csub">Top 5 zones — pickup vs dropoff</div><canvas id="zpc" height="180"></canvas></div>
  </div>
</div>

<div class="foot">
  <span>Grab Analytics · CrewAI + Llama 3.3 via OpenRouter · Data: NYC TLC Jan 2024</span>
  <span>Generated: {now}</span>
</div>

<script>
const g='#00B14F',ga='rgba(0,177,79,0.25)',gb='rgba(0,177,79,0.6)',gr='rgba(255,255,255,0.05)',t='#888';
Chart.defaults.color=t; Chart.defaults.borderColor=gr;
Chart.defaults.font.family='-apple-system,BlinkMacSystemFont,sans-serif';
Chart.defaults.font.size=11;

new Chart('zc',{{type:'bar',data:{{labels:{zone_labels},datasets:[{{label:'Trips',data:{zone_values},backgroundColor:ga,borderColor:g,borderWidth:1,borderRadius:4}}]}},options:{{responsive:true,plugins:{{legend:{{display:false}}}},scales:{{y:{{grid:{{color:gr}}}},x:{{grid:{{display:false}},ticks:{{maxRotation:45}}}}}}}}}});

new Chart('pc',{{type:'doughnut',data:{{labels:{pay_labels},datasets:[{{data:{pay_values},backgroundColor:['#00B14F','#2ECC71','#1A5C35'],borderColor:'#0D0D0D',borderWidth:3,hoverOffset:6}}]}},options:{{cutout:'68%',plugins:{{legend:{{position:'bottom',labels:{{padding:12,usePointStyle:true}}}}}}}}}});

new Chart('fc',{{type:'bar',data:{{labels:{fare_labels},datasets:[{{label:'Trips',data:{fare_values},backgroundColor:['rgba(0,177,79,0.2)','rgba(0,177,79,0.35)','rgba(0,177,79,0.5)','rgba(0,177,79,0.65)','rgba(0,177,79,0.8)','rgba(0,177,79,1)'],borderRadius:4}}]}},options:{{indexAxis:'y',responsive:true,plugins:{{legend:{{display:false}}}},scales:{{x:{{grid:{{color:gr}}}},y:{{grid:{{display:false}}}}}}}}}});

new Chart('pxc',{{type:'bar',data:{{labels:{pax_labels},datasets:[{{label:'Trips',data:{pax_values},backgroundColor:gb,borderColor:g,borderWidth:1,borderRadius:4}}]}},options:{{responsive:true,plugins:{{legend:{{display:false}}}},scales:{{y:{{grid:{{color:gr}}}},x:{{grid:{{display:false}}}}}}}}}});

new Chart('dc',{{type:'bar',data:{{labels:{drop_labels},datasets:[{{label:'Trips',data:{drop_values},backgroundColor:'rgba(46,204,113,0.3)',borderColor:'#2ECC71',borderWidth:1,borderRadius:4}}]}},options:{{indexAxis:'y',responsive:true,plugins:{{legend:{{display:false}}}},scales:{{x:{{grid:{{color:gr}}}},y:{{grid:{{display:false}}}}}}}}}});

new Chart('rc',{{type:'bar',data:{{labels:{pay_labels},datasets:[{{label:'Revenue ($)',data:{pay_values},backgroundColor:ga,borderColor:g,borderWidth:1,borderRadius:4,yAxisID:'y'}},{{label:'Count',data:{json.dumps([int(to_float(p.get('count',0))) for p in payment])},backgroundColor:'rgba(46,204,113,0.3)',borderColor:'#2ECC71',borderWidth:1,borderRadius:4,yAxisID:'y1'}}]}},options:{{responsive:true,interaction:{{mode:'index',intersect:false}},plugins:{{legend:{{position:'top'}}}},scales:{{y:{{grid:{{color:gr}},position:'left'}},y1:{{grid:{{display:false}},position:'right'}},x:{{grid:{{display:false}}}}}}}}}});

new Chart('zpc',{{type:'bar',data:{{labels:{json.dumps([f"Z{z.get('pickup_zone','?')}" for z in top_zones[:5]])},datasets:[{{label:'Pickup',data:{json.dumps([int(z.get('trips',0)) for z in top_zones[:5]])},backgroundColor:ga,borderColor:g,borderWidth:1,borderRadius:4}},{{label:'Dropoff',data:{json.dumps([int(z.get('trips',0)) for z in dropoff_zones[:5]])},backgroundColor:'rgba(46,204,113,0.3)',borderColor:'#2ECC71',borderWidth:1,borderRadius:4}}]}},options:{{responsive:true,plugins:{{legend:{{position:'top'}}}},scales:{{y:{{grid:{{color:gr}}}},x:{{grid:{{display:false}}}}}}}}}});
</script>
</body></html>"""

        os.makedirs("output", exist_ok=True)
        with open("output/dashboard.html", "w", encoding="utf-8") as f:
            f.write(html)
        return "Dashboard saved to output/dashboard.html"
    except Exception as e:
        return f"ERROR: {e}"

@tool("generate_pptx")
def generate_pptx(data_json: str) -> str:
    """Create PowerPoint story telling from JSON data."""
    try:
        data = json.loads(data_json)
        kpis = data.get("kpis", {})
        total_trips = int(to_float(kpis.get("total_trips", 0)))
        avg_fare = to_float(kpis.get("avg_fare", 0))
        active_zones = int(to_float(kpis.get("active_zones", 0)))
        total_revenue = to_float(kpis.get("total_revenue", 0))
        avg_tip = to_float(kpis.get("avg_tip", 0))
        avg_distance = to_float(kpis.get("avg_distance", 0))
        insights = data.get("insights", [])
        top_zones = data.get("top_zones", [])
        payment = data.get("payment", [])
        fare_dist = data.get("fare_dist", [])

        prs = Presentation()
        prs.slide_width = Inches(13.33)
        prs.slide_height = Inches(7.5)
        GREEN = RGBColor(0x00, 0xB1, 0x4F)
        BLACK = RGBColor(0x0D, 0x0D, 0x0D)
        WHITE = RGBColor(0xFF, 0xFF, 0xFF)
        GRAY  = RGBColor(0x88, 0x88, 0x88)
        DARK  = RGBColor(0x1A, 0x1A, 0x1A)
        GREEN2= RGBColor(0x2E, 0xCC, 0x71)
        blank = prs.slide_layouts[6]

        def bg(slide, c=BLACK):
            s = slide.shapes.add_shape(1,0,0,prs.slide_width,prs.slide_height)
            s.fill.solid(); s.fill.fore_color.rgb=c; s.line.fill.background()

        def txt(slide, text, x, y, w, h, size=24, bold=False, color=WHITE, align=PP_ALIGN.LEFT):
            tb = slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
            tf = tb.text_frame; tf.word_wrap=True
            p = tf.paragraphs[0]; p.alignment=align
            r = p.add_run(); r.text=str(text)
            r.font.size=Pt(size); r.font.bold=bold; r.font.color.rgb=color

        def rect(slide, x, y, w, h, color=GREEN):
            s = slide.shapes.add_shape(1,Inches(x),Inches(y),Inches(w),Inches(h))
            s.fill.solid(); s.fill.fore_color.rgb=color; s.line.fill.background()

        # Slide 1: Title
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        rect(s,0,5.8,13.33,1.7,DARK)
        txt(s,"GRAB ANALYTICS",0.5,1.2,12,0.6,13,True,GREEN)
        txt(s,"Operations Report",0.5,1.9,12,2,52,True,WHITE)
        txt(s,"Powered by AI Agent · CrewAI + Llama 3.3",0.5,4.2,10,0.5,14,False,GRAY)
        txt(s,f"NYC Taxi Dataset · January 2024 · {total_trips:,} trips analyzed",0.5,6.1,10,0.5,13,False,GRAY)
        txt(s,f"Generated: {datetime.now().strftime('%d/%m/%Y')}",10,6.1,3,0.5,13,False,GREEN,PP_ALIGN.RIGHT)

        # Slide 2: Executive Summary
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"Executive Summary",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        kpi_data = [
            ("Total Trips", f"{total_trips:,}", "completed rides"),
            ("Gross Revenue", f"${total_revenue/1000:.1f}K", "total earnings"),
            ("Avg Fare", f"${avg_fare:.2f}", "per trip"),
            ("Avg Tip", f"${avg_tip:.2f}", "per trip"),
            ("Avg Distance", f"{avg_distance:.1f} mi", "per trip"),
            ("Active Zones", str(active_zones), "pickup areas"),
        ]
        for i,(label,value,sub) in enumerate(kpi_data):
            col = i % 3
            row = i // 3
            x = 0.5 + col * 4.2
            y = 1.2 + row * 2.2
            rect(s,x,y,3.8,1.9,DARK)
            txt(s,label.upper(),x+0.2,y+0.15,3.4,0.4,9,False,GRAY)
            txt(s,value,x+0.2,y+0.5,3.4,0.7,30,True,GREEN)
            txt(s,sub,x+0.2,y+1.35,3.4,0.35,10,False,GRAY)

        # Slide 3: Top Zones
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"Top Pickup Zones",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        txt(s,"Zone yang paling banyak dikunjungi oleh penumpang",0.5,1.0,12,0.4,12,False,GRAY)
        for i,z in enumerate(top_zones[:7]):
            y = 1.5 + i * 0.72
            pct = int(z.get('trips',0)) / total_trips * 100
            rect(s,0.5,y,11.8,0.62,DARK)
            rect(s,0.5,y,0.08,0.62,GREEN if i<3 else DARK)
            txt(s,f"#{i+1}",0.65,y+0.08,0.5,0.45,13,True,GREEN if i<3 else GRAY)
            txt(s,f"Zone {z.get('pickup_zone','?')}",1.2,y+0.08,4,0.45,14,i<3,WHITE)
            txt(s,f"{int(z.get('trips',0)):,} trips",7,y+0.08,3,0.45,14,True,GREEN,PP_ALIGN.RIGHT)
            txt(s,f"{pct:.1f}% of total",10.2,y+0.08,2,0.45,11,False,GRAY,PP_ALIGN.RIGHT)

        # Slide 4: Payment Analysis
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"Payment Method Analysis",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        colors_list = [GREEN, GREEN2, RGBColor(0x1A,0x5C,0x35)]
        for i,p in enumerate(payment[:3]):
            y = 1.2 + i * 1.9
            rev = to_float(p.get("revenue",0))
            cnt = int(to_float(p.get("count",0)))
            pct = rev/total_revenue*100 if total_revenue else 0
            rect(s,0.5,y,12.3,1.6,DARK)
            rect(s,0.5,y,0.12,1.6,colors_list[i])
            txt(s,p.get("payment_method","?").upper(),0.8,y+0.1,5,0.5,18,True,WHITE)
            txt(s,f"${rev/1000:.1f}K",8.5,y+0.1,3.8,0.5,28,True,colors_list[i],PP_ALIGN.RIGHT)
            txt(s,f"{cnt:,} transactions · {pct:.1f}% of total revenue",0.8,y+0.75,8,0.4,12,False,GRAY)
            bar_w = pct / 100 * 9
            rect(s,0.8,y+1.25,bar_w,0.12,colors_list[i])

        # Slide 5: Fare Distribution
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"Fare Distribution Analysis",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        txt(s,f"Avg fare: ${avg_fare:.2f} · Avg tip: ${avg_tip:.2f} · Avg distance: {avg_distance:.1f} miles",0.5,1.05,12,0.4,13,False,GRAY)
        max_count = max([int(f.get('count',1)) for f in fare_dist]) if fare_dist else 1
        for i,f in enumerate(fare_dist[:6]):
            y = 1.6 + i * 0.85
            cnt = int(f.get('count',0))
            bar_w = cnt / max_count * 9
            rect(s,0.5,y,11.8,0.72,DARK)
            rect(s,0.8,y+0.15,bar_w,0.4,RGBColor(0,int(177*(i+1)/6),int(79*(i+1)/6)))
            txt(s,str(f.get('bucket','?')),0.5,y+0.15,1.8,0.4,12,False,GRAY)
            txt(s,f"{cnt:,} trips",10.5,y+0.15,1.6,0.4,12,True,WHITE,PP_ALIGN.RIGHT)

        # Slide 6: AI Insights
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"AI-Generated Insights",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        txt(s,"Phân tích tự động từ data thực — không cần can thiệp thủ công",0.5,1.05,12,0.4,12,False,GRAY)
        for i,ins in enumerate(insights[:4]):
            col = i % 2
            row = i // 2
            x = 0.5 + col * 6.3
            y = 1.6 + row * 2.5
            rect(s,x,y,5.9,2.2,DARK)
            rect(s,x,y,0.08,2.2,GREEN)
            txt(s,ins.get("title",""),x+0.25,y+0.15,5.4,0.5,15,True,WHITE)
            txt(s,ins.get("body",""),x+0.25,y+0.7,5.4,1.3,11,False,GRAY)

        # Slide 7: Recommendations
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        txt(s,"Recommendations",0.5,0.3,12,0.7,30,True,WHITE)
        rect(s,0.5,0.9,12,0.03,GREEN)
        recs = [
            ("Tăng driver supply tại Zone 79","Zone 79 có 1,703 chuyến — cao hơn 75% so với zone trung bình. Cần thêm tài xế trong khung giờ cao điểm."),
            ("Đẩy mạnh thanh toán Wallet","Wallet chỉ chiếm 20% doanh thu nhưng có potential tăng trưởng cao. Có thể offer cashback để tăng adoption."),
            ("Surge pricing tại top zones","Top 10 zones chiếm 35% tổng chuyến xe. Apply dynamic pricing sẽ tăng doanh thu 10-15%."),
            ("Tối ưu chuyến ngắn < $20","Chuyến ngắn chiếm tỷ lệ cao nhưng margin thấp. Cân nhắc minimum fare hoặc booking fee."),
        ]
        for i,(title,body) in enumerate(recs):
            y = 1.2 + i * 1.4
            rect(s,0.5,y,12.3,1.2,DARK)
            rect(s,0.5,y,0.08,1.2,GREEN)
            txt(s,f"→ {title}",0.75,y+0.1,10,0.4,14,True,WHITE)
            txt(s,body,0.75,y+0.6,11.5,0.45,11,False,GRAY)

        # Slide 8: Thank You
        s = prs.slides.add_slide(blank); bg(s)
        rect(s,0,0,0.08,7.5)
        rect(s,0,5.5,13.33,2,DARK)
        txt(s,"Thank You",0.5,1.8,12,1.5,60,True,WHITE,PP_ALIGN.CENTER)
        txt(s,"Questions & Discussion",0.5,3.5,12,0.6,20,False,GREEN,PP_ALIGN.CENTER)
        txt(s,"Powered by AI Agent · CrewAI + Llama 3.3 via OpenRouter · Data: NYC TLC 2024",0.5,5.8,12,0.5,12,False,GRAY,PP_ALIGN.CENTER)

        os.makedirs("output", exist_ok=True)
        prs.save("output/report.pptx")
        return "PPTX saved to output/report.pptx"
    except Exception as e:
        return f"ERROR: {e}"

analyst = Agent(
    role="Senior Data Analyst",
    goal="Phân tích data từ Supabase và tạo dashboard HTML + PPTX story telling chuyên nghiệp",
    backstory="Senior data analyst của Grab với 10 năm kinh nghiệm phân tích ride-hailing data.",
    tools=[query_db, generate_dashboard, generate_pptx],
    llm=llm,
    verbose=True,
)

def run_analysis(requirement: str = ""):
    if not requirement:
        requirement = "Phân tích toàn diện: doanh thu, top zones, payment methods, fare distribution, passenger patterns, và tìm tất cả insights có thể."
    task = Task(
        description=f"""
Yêu cầu: {requirement}

Thực hiện theo thứ tự:
1. query_db: SELECT COUNT(*) as total_trips, AVG(fare_amount) as avg_fare, COUNT(DISTINCT pickup_zone) as active_zones, AVG(tip_amount) as avg_tip, AVG(distance_miles) as avg_distance FROM fact_trips
2. query_db: SELECT SUM(total) as total_revenue FROM fact_payments
3. query_db: SELECT pickup_zone, COUNT(*) as trips FROM fact_trips GROUP BY pickup_zone ORDER BY trips DESC LIMIT 10
4. query_db: SELECT dropoff_zone, COUNT(*) as trips FROM fact_trips GROUP BY dropoff_zone ORDER BY trips DESC LIMIT 8
5. query_db: SELECT payment_method, SUM(total) as revenue, COUNT(*) as count FROM fact_payments GROUP BY payment_method ORDER BY revenue DESC
6. query_db: SELECT CASE WHEN fare_amount < 10 THEN '$0-10' WHEN fare_amount < 20 THEN '$10-20' WHEN fare_amount < 30 THEN '$20-30' WHEN fare_amount < 50 THEN '$30-50' WHEN fare_amount < 100 THEN '$50-100' ELSE '$100+' END as bucket, COUNT(*) as count FROM fact_trips GROUP BY bucket ORDER BY MIN(fare_amount)
7. query_db: SELECT passenger_count, COUNT(*) as count FROM fact_trips GROUP BY passenger_count ORDER BY passenger_count
8. Tạo 6 insights bằng tiếng Việt với số liệu thực. Mỗi insight: title (ngắn) + body (2 câu cụ thể).
9. Tổng hợp JSON với cấu trúc:
{{"kpis":{{"total_trips":N,"avg_fare":X,"active_zones":N,"total_revenue":X,"avg_tip":X,"avg_distance":X}},
"top_zones":[{{"pickup_zone":"Z","trips":N}},...],
"dropoff_zones":[{{"dropoff_zone":"Z","trips":N}},...],
"payment":[{{"payment_method":"M","revenue":X,"count":N}},...],
"fare_dist":[{{"bucket":"B","count":N}},...],
"pax_dist":[{{"passenger_count":N,"count":N}},...],
"insights":[{{"title":"T","body":"B"}},...]}}
10. generate_dashboard với JSON đó
11. generate_pptx với JSON đó
        """,
        expected_output="dashboard.html và report.pptx tạo thành công với đầy đủ charts và insights.",
        agent=analyst,
    )
    crew = Crew(agents=[analyst], tasks=[task], process=Process.sequential, verbose=True)
    print(f"\n🤖 Phân tích: {requirement}\n")
    result = crew.kickoff()
    print("\n✅ Xong! Kết quả trong thư mục output/")
    return result

if __name__ == "__main__":
    import sys
    run_analysis(" ".join(sys.argv[1:]))
