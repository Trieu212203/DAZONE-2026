"""Dựng slide vòng 2 từ kết quả phân tích.

`build` ghi thư mục nguồn của deck (project/...), `render` in ra PDF bằng Chromium.
Lời kết luận viết tay; mọi con số lấy từ analysis.run().
"""
import json
import math
import subprocess
from pathlib import Path

from .framework import GO, STOP
from .text import USE, n, p, sg

HERE = Path(__file__).parent
G, B, L = "#00A854", "#0033C9", "#A8CBFF"   # Mở rộng, Dừng/làm lại, còn lại
FONT = "https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600;700;800&display=swap"
TITLE = "DAZONE vòng 2: chất lượng NPU theo campaign"
GROUPS = [("Cửa sổ 14, 45 hoặc 60 ngày", ["Cửa sổ 14 ngày", "Cửa sổ 45 ngày", "Cửa sổ 60 ngày"]),
          ("Bỏ qua 1 giờ, 3 ngày hoặc 7 ngày đầu", ["Bỏ qua 1 giờ đầu", "Bỏ qua 3 ngày đầu", "Bỏ qua 7 ngày đầu"]),
          ("Khoảng tin cậy 99% thay vì 95%", ["Khoảng tin cậy 99%"]),
          ("Kỳ vọng theo use case thay vì ngành", ["Kỳ vọng theo use case"])]
SECTIONS = {"s1": ("Kết luận chính", "cover"), "s2": ("Khám phá dữ liệu NPU", "data"),
            "s3": ("Framework đánh giá", "framework"), "s4": ("So sánh campaign", "map"),
            "s5": ("Dashboard và đề xuất", "dashboard")}


def pages(r, IMG):
    """Danh sách (id, html) theo thứ tự trình bày."""
    t, chain, shared, n_rho = r["tables"], r["chain"], r["shared"], r["n_rho"]
    ab = r["ab_size"]
    c, a, s, rho = t["campaigns"], t["actions"], t["summary"], t["validation"]
    dd = t["deep_dive"].rename(columns=str)
    slides=[]
    def add(i,cls,body,note): slides.append((i,f'<section id="{i}" class="{cls}">\n{body}\n<aside>{note}</aside>\n</section>\n'))
    foot=lambda t:f'<p class="foot">{t}</p>'
    cpq=a.cost_per_quality
    add('cover','dark cover','''<p class="eyebrow">DAZONE 2026 · Vòng 2 · DATAISM</p>
    <h1>Campaign nào mang về người dùng ở lại?</h1>
    <p class="lead">Đánh giá chất lượng New Paying User từ các chiến dịch khuyến mãi tại ZaloPay, tháng 6 đến tháng 12/2022</p>
    <div class="stripe"><div class="s1"></div><div class="s2"></div><div class="s3"></div></div>''','Mở đầu bằng câu hỏi của đề: đánh giá campaign không chỉ theo số NPU mà theo chất lượng người dùng.')
    def hb(lab,v,col,mx,txt): return f'<div class="hb"><p class="hl">{lab}</p><div class="bar" style="width:{1050*v/mx:.0f}px;background:{col}"></div><p class="hv">{txt}</p></div>'
    r=lambda k:a.loc[k]
    add('answer','light',f'''<h2>{n(a.campaigns[STOP])} campaign dùng {p(a.share_discount[STOP])} ngân sách, tạo {p(a.share_quality[STOP])} NPU chất lượng</h2>
    <div class="blocks">
    <div class="bl"><h3>Dừng/làm lại · {n(a.campaigns[STOP])} campaign</h3>{hb('Discount',r(STOP).share_discount,B,.5,p(r(STOP).share_discount))}{hb('NPU chất lượng',r(STOP).share_quality,L,.5,p(r(STOP).share_quality))}</div>
    <div class="bl"><h3>Mở rộng · {n(a.campaigns[GO])} campaign</h3>{hb('Discount',r(GO).share_discount,B,.5,p(r(GO).share_discount))}{hb('NPU chất lượng',r(GO).share_quality,G,.5,p(r(GO).share_quality))}</div></div>
    <p class="call">Một NPU chất lượng ở nhóm Dừng tốn {n(cpq[STOP])} đ, gấp {n(cpq[STOP]/cpq[GO],1)} lần nhóm Mở rộng ({n(cpq[GO])} đ).</p>
    {foot('NPU chất lượng: quay lại tự nguyện, không khuyến mãi, từ sau 24 giờ đến ngày 30. Phần còn lại thuộc các nhóm khác.')}''','Đây là kết luận chính. Hai nhóm có cùng số campaign nhưng hiệu quả ngân sách rất khác nhau. Discount tính trong 30 ngày đầu của mỗi NPU.')
    big=c.head(10)
    rows=''.join(f'<div class="hb"><p class="hl">{i}</p><div class="bar" style="width:{1050*v.npu/big.npu.max():.0f}px;background:{G if v.action==GO else B if v.action==STOP else L}"></div><p class="hv">{n(v.npu)}</p><p class="hn">{v.action}</p></div>' for i,v in big.iterrows())
    CAMPAIGNS=('campaigns','light',f'''<h2>10 campaign mang về {p(s.top10_share,0)} NPU, nhưng chỉ {(big.action==GO).sum()} đáng mở rộng</h2>
    <p class="sub">Số NPU của 10 campaign lớn nhất và nhãn hành động (cách gán ở slide 9)</p>
    <div class="rowbars">{rows}</div>
    {foot(f'{n(s.campaigns_under_10)} trong {n(s.campaigns)} campaign có dưới 10 NPU, nên không đủ dữ liệu để kết luận riêng từng campaign.')}''','Ngân sách tập trung ở vài campaign lớn, nên quyết định đúng ở nhóm này có tác động lớn nhất.')
    add('data','white',f'''<h2>Dữ liệu: {n(s.npu)} NPU từ {n(s.campaigns)} campaign</h2>
    <div class="stats"><div><p class="big">{n(s.transactions)}</p><p>giao dịch, {p(s.success_rate)} thành công</p></div><div><p class="big">{n(s.npu)}</p><p>NPU có khuyến mãi ở giao dịch đầu</p></div><div><p class="big">{n(s.cac_first_tx)} đ</p><p>discount giao dịch đầu trên mỗi NPU</p></div></div>
    <h3 class="mt">Ba quy tắc để so sánh công bằng</h3>
    <div class="cards"><div class="card"><h3>Cùng cửa sổ 30 ngày</h3><p>NPU tháng 6 và tháng 11 có thời gian quay lại như nhau. Loại {n(s.npu-s.npu_mature)} NPU chưa đủ thời gian quan sát.</p></div><div class="card"><h3>Bỏ qua 24 giờ đầu</h3><p>Trong số NPU có giao dịch thứ hai, {p(s.second_within_1h,0)} thực hiện ngay trong một giờ. Đó chưa phải là quay lại.</p></div><div class="card"><h3>So trong cùng ngành</h3><p>Mỗi campaign được so với mức kỳ vọng của cùng danh mục merchant và cùng tháng.</p></div></div>''','CAC 28.443 đồng chỉ gồm discount của giao dịch đầu. Con số 62.199 đồng trong bản trước chia toàn bộ discount cả kỳ cho NPU nên đã được thay.')
    add(*CAMPAIGNS)
    use=t['usecases'].reset_index(level=0,drop=True)
    q=use[use.npu_mature>=400].sort_values('organic_retention',ascending=False)
    rows=''.join(f'<div class="hb"><p class="hl wide">{USE[k]}</p><div class="bar" style="width:{850*v.organic_retention/.7:.0f}px;background:{G if k=="Obligation_Payment_Education_Fee" else B if k=="Obligation_Payment_Loan_Repayment" else L}"></div><p class="hv">{p(v.organic_retention)}</p><p class="hn">{n(v.npu)} NPU</p></div>' for k,v in q.iterrows())
    edu,loan=use.loc['Obligation_Payment_Education_Fee'],use.loc['Obligation_Payment_Loan_Repayment']
    add('usecase','white',f'''<h2>Cùng ngành thanh toán: học phí giữ {p(edu.organic_retention,0)} khách, trả nợ vay {p(loan.organic_retention,0)}</h2>
    <p class="sub">Retention tự nguyện 30 ngày, theo use case của giao dịch đầu</p>
    <div class="rowbars">{rows}</div>
    {foot('Use case từ 400 NPU đủ 30 ngày quan sát. Tên tiếng Việt do nhóm diễn giải từ mã danh mục trong dữ liệu.')}''',f'Hai use case cùng thuộc Obligation Payment. Hai use case đông NPU nhất là nạp điện thoại và tiện ích lại nằm ở nửa dưới. Vì vậy phải so campaign với mức kỳ vọng, không so trực tiếp.')
    mo=t['monthly'];full=mo[mo.mature_share==1]
    bars=''.join(f'<div class="col"><p class="cv">{p(v.organic_retention)}</p><div style="height:{v.organic_retention*1000:.0f}px;background:{G if v.organic_retention==full.organic_retention.max() else L}"></div><p class="cl">Tháng {int(k[5:])}</p><p class="cs">{n(v.npu)} NPU<br>CAC {n(v.cac)} đ</p></div>' for k,v in full.iterrows())
    hi,lo=full.organic_retention.idxmax(),full.organic_retention.idxmin()
    add('time','light',f'''<h2>Tháng {int(hi[5:])} giữ khách tốt nhất với CAC thấp nhất</h2>
    <p class="sub">Retention tự nguyện 30 ngày, theo tháng của giao dịch đầu</p>
    <div class="cols months">{bars}</div>
    {foot(f'Tháng 12 có {n(mo.npu.iloc[-1])} NPU nhưng hầu hết chưa đủ 30 ngày quan sát. Dữ liệu là mẫu, không dùng để suy ra tăng trưởng NPU.')}''',f'Tháng {int(lo[5:])} có CAC cao nhất nhưng retention thấp nhất: chi nhiều hơn không đồng nghĩa với giữ khách tốt hơn.')
    assert full.cac.idxmin()==hi and full.cac.idxmax()==lo
    def col(v,lab,sub,cl): return f'<div class="col"><p class="cv">{v:.0f}%</p><div style="height:{v*5.6:.0f}px;background:{cl}"></div><p class="cl">{lab}</p><p class="cs">{sub}</p></div>'
    lv,cu=t['later_value'],t['return_curve']
    add('behavior','white',f'''<h2>Quay lại tự nguyện là tín hiệu của giá trị lâu dài</h2>
    <p class="sub">Tỷ lệ NPU còn giao dịch tự nguyện ở ngày 31–90, chia theo hành vi 30 ngày đầu</p>
    <div class="split"><div class="cols">{col(100*lv.rate['organic'],'Quay lại tự nguyện',n(lv.npu['organic'])+' NPU',G)}{col(100*lv.rate['promo'],'Chỉ quay lại nhờ khuyến mãi',n(lv.npu['promo'])+' NPU',B)}{col(100*lv.rate['none'],'Không quay lại',n(lv.npu['none'])+' NPU',L)}</div>
    <div class="side"><h3>Trong 30 ngày đầu</h3><p class="big">{p(s.retention_30d)}</p><p>NPU quay lại, tính cả nhờ khuyến mãi</p><p class="big gr">{p(s.organic_retention_30d)}</p><p>NPU quay lại tự nguyện, gần một nửa trong số đó ngay 7 ngày đầu ({p(cu.organic[7])})</p></div></div>''','Người quay lại tự nguyện trong 30 ngày đầu có khả năng ở lại gấp ba người không quay lại. Vì vậy nhóm chọn retention tự nguyện làm chỉ số chính.')
    F=[('Retention','Quay lại trong 30 ngày','Khách có trở lại không?'),('Promotion dependency','Retention tự nguyện (chỉ số chính)','Khách có ở lại khi không còn ưu đãi?'),('Engagement','Số giao dịch quay lại mỗi NPU','Khách dùng thường xuyên không?'),('Monetary value','Số tiền tự trả mỗi NPU','Khách chi bao nhiêu khi không có ưu đãi?'),('Behavioral expansion','Tỷ lệ dùng từ 2 danh mục','Khách có mở rộng sang dịch vụ khác?'),('Hiệu quả chi phí','Discount 30 ngày / NPU chất lượng','Giữ được một khách tốn bao nhiêu?')]
    add('framework','light','''<h2>Framework: năm chiều chất lượng, đặt cạnh chi phí</h2>
    <table><tr><th>Chiều đánh giá</th><th>Chỉ số trong 30 ngày đầu</th><th>Câu hỏi trả lời</th></tr>'''+''.join(f'<tr{" class=hi" if i in(1,5) else ""}><td><b>{x}</b></td><td>{y}</td><td>{z}</td></tr>' for i,(x,y,z) in enumerate(F))+'''</table>
    <p class="call">Hai dòng tô xanh quyết định nhãn hành động; bốn dòng còn lại giúp giải thích lý do.</p>''','Năm chiều đầu theo gợi ý của đề. Nhóm bổ sung chi phí vì chất lượng chỉ có nghĩa khi đặt cạnh ngân sách.')
    add('rules','white',f'''<h2>Từ hai chỉ số đến một hành động</h2>
    <div class="matrix"><div class="cell go"><h3>Mở rộng</h3><p>Chất lượng cao, chi phí thấp</p><p class="big">{n(a.campaigns[GO])}</p></div><div class="cell keep"><h3>Giữ, giảm chi phí</h3><p>Chất lượng cao, chi phí cao</p><p class="big">{n(a.campaigns["Giữ, giảm chi phí"])}</p></div><div class="cell watch"><h3>Theo dõi</h3><p>Chưa khác biệt rõ</p><p class="big">{n(a.campaigns["Theo dõi"])}</p></div><div class="cell stop"><h3>Dừng/làm lại</h3><p>Chất lượng thấp, chi phí cao</p><p class="big">{n(a.campaigns[STOP])}</p></div></div>
    <div class="two"><p><b>Cao hoặc thấp:</b> cả khoảng tin cậy 95% nằm trên hoặc dưới cả mức chung ({p(s.organic_retention_30d)}) lẫn kỳ vọng ngành.</p><p><b>Ngưỡng chi phí:</b> {n(s.cost_per_quality)} đ cho một NPU chất lượng, bằng mức trung bình toàn hệ thống.</p></div>
    <p class="call">Số NPU gần như không dự báo được chất lượng về sau (tương quan {n(rho['Số NPU'],2)}). Retention tự nguyện dự báo tốt hơn nhiều ({n(rho['Retention tự nguyện 30 ngày'],2)}).</p>
    {foot(f'{len(c)} campaign có từ 100 NPU đủ 30 ngày quan sát. Tương quan hạng Spearman với hành vi ngày 31–90, trên {n_rho} campaign.')}''','Ngưỡng 100 NPU là giả định để khoảng tin cậy đủ hẹp. Trường hợp chất lượng thấp nhưng rẻ có trong quy tắc nhưng hiện không campaign nào rơi vào.')
    W,H=1120,680;lo,hi=15000,2e6
    X=lambda v:70+math.log(min(max(v,lo),hi)/lo)/math.log(hi/lo)*(W-110);Y=lambda v:20+(.32-v)/.9*(H-80)
    sv='';pts=c.sort_values('npu',ascending=False)
    for i,v in pts.iterrows():
        k=G if v.action==GO else B if v.action==STOP else L
        sv+=f'<circle cx="{X(v.cost_per_quality):.0f}" cy="{Y(v.vs_expected):.0f}" r="{6+math.sqrt(v.npu)/2.6:.1f}" fill="{k}" fill-opacity=".85" stroke="#F1F7FF" stroke-width="2"/>'
    lb=''
    def P(x,y,t,cl='ax',w=None,al='left'): 
        return f'<p class="{cl}" style="left:{x:.0f}px;top:{y:.0f}px;'+(f'width:{w}px;text-align:{al}' if w else '')+f'">{t}</p>'
    for i,dx,dy in[(8932,40,-16),(7623,28,-18),(8300,28,-16),(8202,26,2),(8289,24,-16),(9448,-88,2)]: v=c.loc[i];lb+=P(X(v.cost_per_quality)+dx,Y(v.vs_expected)+dy,str(i),'id')
    for v in(20,50,100,200,500,1000): lb+=P(X(v*1000)-50,H-52,f'{n(v)}k','ax',100,'center')
    for v in(.2,-.2,-.4): lb+=P(0,Y(v)-16,('+' if v>0 else '−')+str(int(abs(v)*100)),'ax',50,'right')
    lb+=P(W-400,Y(0)-38,'bằng kỳ vọng ngành','ax',380,'right')+P(70,H-14,'Chi phí cho một NPU chất lượng (đ, thang log)','ax',W-110,'center')
    add('map','light',f'''<h2>Campaign đông nhất, 8932, nằm ở vùng kém và đắt</h2>
    <div class="split map"><div class="plot"><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" aria-label="Biểu đồ {len(c)} campaign: chi phí cho một NPU chất lượng và retention tự nguyện so với kỳ vọng ngành"><line x1="70" x2="{W-20}" y1="{Y(0):.0f}" y2="{Y(0):.0f}" stroke="#7C93C7" stroke-width="2"/>{sv}</svg>{lb}</div>
    <div class="side"><h3>Cách đọc</h3><p>Lên cao: giữ khách tốt hơn campaign cùng ngành, tính bằng điểm %.</p><p>Sang trái: rẻ hơn. Trên 2 triệu đ được dồn về mép phải.</p><p>Cỡ chấm: số NPU.</p><div class="key"><div style="background:{G}"></div><p>Mở rộng</p></div><div class="key"><div style="background:{B}"></div><p>Dừng/làm lại</p></div><div class="key"><div style="background:{L}"></div><p>Các nhóm còn lại</p></div></div></div>''','Campaign 8932 kéo nhiều NPU nhất hệ thống, nhưng giữ khách kém kỳ vọng ngành 16 điểm phần trăm. Chi phí trên 2 triệu đồng được dồn về mép phải.')
    ro,ho=t['robustness'],t['holdout']
    add('robust','white',f'''<h2>Nhãn vẫn đúng trên người dùng chưa dùng để gán nhãn</h2>
    <p class="sub">Gán nhãn trên một nửa NPU, đo retention tự nguyện trên nửa còn lại, lặp 50 lần</p>
    <div class="pairbig"><div class="cell go"><h3>Mở rộng</h3><p class="big">{p(ho.organic_retention[GO])}</p><p>{n(ho.cost_per_quality[GO])} đ cho một NPU chất lượng</p></div><div class="cell stop"><h3>Dừng/làm lại</h3><p class="big">{p(ho.organic_retention[STOP])}</p><p>{n(ho.cost_per_quality[STOP])} đ cho một NPU chất lượng</p></div></div>
    <table class="rob"><tr><th>Đổi giả định</th><th>Giữ nguyên nhãn</th><th>Đảo giữa Mở rộng và Dừng</th></tr>{"".join(f"<tr><td>{x}</td><td>{p(ro.same[y].min(),0) if len(y)==1 else p(ro.same[y].min(),0)+' – '+p(ro.same[y].max(),0)}</td><td>{ro.flipped[y].sum()}</td></tr>" for x,y in GROUPS)}</table>''','Đổi giả định chỉ làm một số campaign chuyển giữa Theo dõi và nhóm bên cạnh. Không campaign nào nhảy từ Mở rộng sang Dừng hay ngược lại.')
    def tb(ids,cl): return f'<table class="{cl}"><tr><th>Campaign</th><th>NPU</th><th>Tự nguyện</th><th>So ngành</th><th>Chi phí (đ)</th></tr>'+''.join(f'<tr><td><b>{i}</b></td><td>{n(c.npu[i])}</td><td>{p(c.organic_retention[i])}</td><td>{sg(c.vs_expected[i])}</td><td>{n(c.cost_per_quality[i])}</td></tr>' for i in ids)+'</table>'
    top=lambda k:c[c.action==k].sort_values('npu',ascending=False).index[:6]
    add('ranking','white',f'''<h2>Nên chuyển ngân sách từ đâu sang đâu</h2>
    <div class="pair"><div><h3 class="tg">Mở rộng: 6 campaign lớn nhất</h3>{tb(top(GO),'go')}</div><div><h3 class="tb">Dừng/làm lại: 6 campaign lớn nhất</h3>{tb(top(STOP),'st')}</div></div>
    {foot('Tự nguyện: retention tự nguyện 30 ngày. So ngành: chênh lệch với kỳ vọng, điểm %. Chi phí: discount 30 ngày cho một NPU chất lượng.')}''','Danh sách đầy đủ có trong dashboard. Nêu ví dụ 9448: giữ 67,6 phần trăm với chi phí khoảng 35 nghìn đồng.')
    x,y=dd['7623'],dd['8932']
    cr=[('NPU',n(x.npu),n(y.npu)),('Discount giao dịch đầu',n(x.cac)+' đ',n(y.cac)+' đ'),('Retention tự nguyện 30 ngày',p(x.organic_retention),p(y.organic_retention)),(f'Riêng tháng {int(shared[0][5:])}, khi cả hai cùng chạy',p(x.same_month),p(y.same_month)),('Kỳ vọng ngành',p(x.expected),p(y.expected)),('Còn giao dịch tự nguyện ngày 31–90',p(x.organic_31_90),p(y.organic_31_90)),('Discount 30 ngày mỗi NPU',n(x.discount_30d)+' đ',n(y.discount_30d)+' đ'),('Chi phí cho một NPU chất lượng',n(x.cost_per_quality)+' đ',n(y.cost_per_quality)+' đ')]
    add('compare','light','''<h2>Cùng giảm 10.000 đ, 7623 giữ khách gấp đôi 8932</h2>
    <p class="sub">Cả hai campaign chủ yếu là nạp điện thoại và data</p>
    <table class="cmp tight"><tr><th>Chỉ số</th><th>7623 · tốt</th><th>8932 · chưa tốt</th></tr>'''+''.join(f'<tr{" class=hi" if i in(2,7) else ""}><td>{u}</td><td>{v}</td><td>{w}</td></tr>' for i,(u,v,w) in enumerate(cr))+'</table>'+foot('Trừ dòng NPU, chỉ tính NPU đủ thời gian quan sát. Kỳ vọng ngành khác nhau vì hai campaign chủ yếu chạy ở các tháng khác nhau.'),'Hai campaign cùng ngành, cùng mức giảm, nhưng 7623 chủ yếu chạy tháng 6 đến 8, 8932 từ tháng 8 đến 12. Vì vậy nhóm so thêm riêng tháng 8: khoảng cách vẫn còn nguyên. Chi phí cho một khách chất lượng chênh nhau gần sáu lần.')
    add('why','white',f'''<h2>8932 giữ khách kém, đi kèm ba dấu hiệu săn ưu đãi</h2>
    <div class="cards tall"><div class="card"><p class="big">{p(y.amount_20k,0)}</p><h3>giao dịch đúng 20.000 đ</h3><p>Mức giảm 10.000 đ tương đương nửa giá. Ở 7623, giao dịch đầu trung vị là {n(x.first_amount)} đ.</p></div><div class="card"><p class="big">{p(y.new_account)}</p><h3>tài khoản mở dưới 7 ngày</h3><p>Ở 7623 là {p(x.new_account)}. Gần một nửa NPU của 8932 vừa mới mở ví.</p></div><div class="card"><p class="big">{n(y.promo_tx,1)}</p><h3>lượt khuyến mãi mỗi NPU</h3><p>Ở 7623 là {n(x.promo_tx,1)}. NPU của 8932 dùng tiếp chuỗi {', '.join(map(str,sorted(chain[8932])[:-1]))} và {max(chain[8932])}.</p></div></div>
    <p class="call">{p(1-y.retention,0)} NPU của 8932 không quay lại sau 24 giờ đầu.</p>
    <p class="foot">Tính trên {n(y.npu_mature)} NPU của 8932 đủ 30 ngày quan sát. Đây là liên hệ quan sát được, chưa phải bằng chứng nhân quả.</p>''','Không thấy dấu hiệu dùng chung thiết bị hoặc IP. Người săn ưu đãi là cách diễn giải của nhóm từ ba tín hiệu này. Cần A/B test để xác nhận.')
    add('dashboard','light',f'''<h2>Dashboard để theo dõi và ra quyết định</h2>
    <div class="split dash"><img src="{IMG}" alt="Ảnh chụp dashboard: bộ lọc, năm chỉ số, biểu đồ campaign và bảng xếp hạng" width="1180" height="670">
    <div class="side"><h3>Tổng quan</h3><p>Năm chỉ số, lọc theo tháng, ngành, use case và nhóm hành động.</p><h3>So sánh</h3><p>Bản đồ và bảng campaign, xu hướng tháng, đường quay lại, ngành và use case.</p><h3>Chi tiết</h3><p>Đặt hai campaign bất kỳ cạnh nhau.</p></div></div>''','Chuyển sang demo trực tiếp dashboard tại đây nếu có thời gian.')
    add('actions','dark','''<h2>Đề xuất: ba việc nên làm trước</h2>
    <div class="steps"><div class="step"><p class="num">1</p><div><h3>Chuyển ngân sách có kiểm soát</h3><p>Giảm dần nhóm Dừng, bắt đầu với 8932 và 8202. Tăng từng bước cho 7623, 8927 và 9448, theo dõi chi phí mỗi NPU chất lượng.</p></div></div><div class="step"><p class="num">2</p><div><h3>Thiết kế lại 8932</h3><p>Thử giao dịch tối thiểu 50.000 đ. Mở ưu đãi kế tiếp sau một giao dịch tự nguyện, thay vì phát liền chuỗi voucher.</p></div></div><div class="step"><p class="num">3</p><div><h3>Đổi KPI campaign</h3><p>Báo cáo retention tự nguyện 30 ngày và chi phí mỗi NPU chất lượng bên cạnh số NPU.</p></div></div></div>''','Tăng ngân sách từng bước vì hiệu quả có thể giảm khi mở rộng quy mô.')
    add('limits','white',f'''<h2>Điều cần kiểm chứng trước khi nhân rộng</h2>
    <div class="cards"><div class="card"><h3>Chưa có nhóm đối chứng</h3><p>Dữ liệu cho biết campaign nào thu hút NPU tốt hơn, chưa chứng minh campaign tạo ra chất lượng đó.</p></div><div class="card"><h3>Chưa có doanh thu</h3><p>Chi phí chỉ gồm discount, nên chưa tính được LTV/CAC thật.</p></div><div class="card"><h3>Ngưỡng là giả định</h3><p>100 NPU, 24 giờ và 30 ngày do nhóm chọn. Đổi các ngưỡng không làm đảo kết luận chính.</p></div></div>
    <div class="next"><h3>Bước tiếp theo: A/B test trên 8932</h3><p>So thiết kế hiện tại với bản mới (tối thiểu 50.000 đ, ưu đãi mở theo giao dịch tự nguyện). Đo retention tự nguyện sau 30 ngày. Cần khoảng {n(round(ab,-2))} NPU mỗi nhóm để phát hiện mức tăng 5 điểm %.</p></div>''','Cỡ mẫu tính với mức ý nghĩa 5% và lực kiểm định 80%. Kết thúc bằng lời mời thảo luận về thử nghiệm.')
    return slides


def build(r, folder, image):
    folder = Path(folder) / "project"
    (folder / "slides").mkdir(parents=True, exist_ok=True)
    for old in (folder / "slides").glob("*.html"):
        old.unlink()
    made = pages(r, image)
    for i, html in made:
        (folder / "slides" / f"{i}.html").write_text(html, encoding="utf-8")
    (folder / "deck.css").write_text((HERE / "slides.css").read_text(encoding="utf-8"), encoding="utf-8")
    deck = {"v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-22T06:44:31Z"}, "lists": "css",
            "format": {"v": 1, "shared": ["project/deck.css"]}, "title": TITLE,
            "order": [i for i, _ in made], "cover": "cover",
            "sections": {k: {"description": d, "start": i} for k, (d, i) in SECTIONS.items()},
            "faces": {"be-vietnam-pro": {"family": "Be Vietnam Pro", "href": FONT}}, "designSystems": []}
    (folder / "deck.json").write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
    return made


def to_html(made):
    css = (HERE / "slides.css").read_text(encoding="utf-8")
    base = ("body{margin:0}aside{display:none}h1,h2,h3,p{margin:0}section{position:relative;width:1920px;height:1080px;"
            "overflow:hidden;break-after:page}section:last-child{break-after:auto}@page{size:1920px 1080px;margin:0}"
            "*{-webkit-print-color-adjust:exact}")
    return (f'<!DOCTYPE html><html lang="vi"><meta charset="utf-8"><title>{TITLE}</title>'
            f'<link rel="stylesheet" href="{FONT}"><style>{base}{css}</style>' + "".join(h for _, h in made))


def render(mode, src, out):
    """Chụp dashboard ("shot") hoặc in slide ra PDF ("pdf"); báo lỗi nếu slide bị tràn."""
    subprocess.run(["node", str(HERE / "render.js"), mode, str(src), str(out)], check=True)
