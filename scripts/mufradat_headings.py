"""Detailed medicine headings, excluding comparison tables and generic subheadings."""

def medicine_headings(s, p):

    # Detailed headings take priority over comparison labels.
    if s.select('.drug-big-name'): es=s.select('.drug-big-name')
    elif s.select('.drug-name-main'):es=s.select('.drug-name-main')
    elif s.select('.drug-name-urdu,.drug-main-name,.herb-name,.drug-name-ur,.herb-name-urdu,.urdu-name,.hero-name-ur,.hero-name-ar,.hero-name'):es=s.select('.drug-name-urdu,.drug-main-name,.herb-name,.drug-name-ur,.herb-name-urdu,.urdu-name,.hero-name-ur,.hero-name-ar,.hero-name')
    elif s.select('.drug-title'):es=s.select('.drug-title')
    elif p.name=='8.anar.html' or p.name=='12.hel.html':es=s.select('.drug-name')
    else:
     es=[e for e in s.select('h2') if not any(x in e.get_text() for x in ['ماہیت','افعال','موازن','جدول','استعمال','نظر','زبان','مزاج','احتیاط','تحقیق','مرکبات','معلومات','حفظ','نکات','طریقہ','اجزاء','فوائد','مضر','خوراک','ترکیب','بدل','نفع','چھلکا','روغن','کیمیائی','تفارق','اقسام','زہریلے'])]
    return es
