#!/usr/bin/env python3
"""Build translated copies of site pages: _i18n/build.py
For each language in LANGS and each page that has strings in _i18n/<lang>.json,
writes <lang>/<page> with lang/dir set, asset paths fixed, links pointed at
translated pages (or back to the Arabic page), hreflang tags and the language menu.
Also injects hreflang + language menu into the Arabic pages."""
import json, re, os, html
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE='https://sihamsaleh.github.io/unicorn-site/'
_seo=os.path.join(ROOT,'_internal','seo','apply_seo.py')
if os.path.exists(_seo):
    _m=re.search(r'^BASE = "([^"]+)"',open(_seo,encoding='utf-8').read(),re.M)
    if _m: BASE=_m.group(1)
# code: (label, dir, og_locale, pages translated)
_PAGES=['index.html','about.html','services.html','deal-arrangement.html','reports.html','special-reports.html','opportunities.html','medina.html','madinah-projects.html','find-opportunity.html','advisory-request.html','create-your-opportunity.html','book-a-free-consultation.html','contact.html','subscribe.html']
LANGS={'en':('English','ltr','en_US',_PAGES)}
AR_LABEL='العربية'
ar_re=re.compile(r'[\u0600-\u06FF]')

def url(lang,page):
    p='' if page=='index.html' else page
    return BASE+(lang+'/' if lang else '')+p

def alternates(page):
    out=['<link rel="alternate" hreflang="ar" href="%s">'%url('',page)]
    for c,(lab,d,loc,pages) in LANGS.items():
        if page in pages: out.append('<link rel="alternate" hreflang="%s" href="%s">'%(c,url(c,page)))
    out.append('<link rel="alternate" hreflang="x-default" href="%s">'%url('',page))
    return '<!--i18n-alt-->'+''.join(out)+'<!--/i18n-alt-->'

GLOBE='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M3 12h18M12 3c2.6 2.8 3.8 5.8 3.8 9s-1.2 6.2-3.8 9c-2.6-2.8-3.8-5.8-3.8-9S9.4 5.8 12 3z" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>'
def menu(cur,page,prefix):
    items=[('ar',AR_LABEL,'rtl')]+[(c,v[0],v[1]) for c,v in LANGS.items() if page in v[3]]
    cur_label=dict((c,l) for c,l,_ in items)[cur]
    lis=''
    for c,l,d in items:
        href=prefix+('' if c=='ar' else c+'/')+('' if page=='index.html' else page)
        if not href: href='./'
        lis+='<li><a href="%s" hreflang="%s" lang="%s" dir="%s"%s>%s</a></li>'%(href,c,c,d,' aria-current="true"' if c==cur else '',l)
    return ('<!--i18n-menu--><div class="dd nav-more lang-sw"><button class="navlink" type="button" aria-expanded="false" aria-haspopup="true" aria-label="%s">%s<span>%s</span></button><ul>%s</ul></div><!--/i18n-menu-->'
            %('Language' if cur!='ar' else 'اللغة',GLOBE,cur_label,lis))

def mmenu(cur,page,prefix):
    items=[('ar',AR_LABEL,'rtl')]+[(c,v[0],v[1]) for c,v in LANGS.items() if page in v[3]]
    a=''
    for c,l,d in items:
        href=prefix+('' if c=='ar' else c+'/')+('' if page=='index.html' else page) or './'
        a+='<a href="%s" hreflang="%s" lang="%s" dir="%s"%s>%s</a>'%(href,c,c,d,' aria-current="true"' if c==cur else '',l)
    return '<!--i18n-menu--><div class="m-lang" aria-label="%s">%s</div><!--/i18n-menu-->'%('Language' if cur!='ar' else 'اللغة',a)

def strip_old(s):
    s=re.sub(r'<!--i18n-alt-->.*?<!--/i18n-alt-->','',s,flags=re.S)
    s=re.sub(r'<!--i18n-menu-->.*?<!--/i18n-menu-->','',s,flags=re.S)
    return s

def inject(s,cur,page,prefix):
    s=strip_old(s)
    if not any(page in v[3] for v in LANGS.values()): return s
    s=s.replace('<link rel="canonical"',alternates(page)+'\n<link rel="canonical"',1)
    css=prefix+'assets/css/i18n.css'
    s=re.sub(r'(<link rel="stylesheet" href="[^"]*site\.css[^"]*">)',lambda m:m.group(1)+'<!--i18n-alt--><link rel="stylesheet" href="%s"><!--/i18n-alt-->'%css,s,count=1)
    s=re.sub(r'(<div class="mnav" id="mnav">.*?)(\n  <div><a href="[^"]*contact\.html")',lambda m:m.group(1)+mmenu(cur,page,prefix)+m.group(2),s,count=1,flags=re.S)
    # desktop header: before the contact button; mobile: inside the menu footer
    s=re.sub(r'(<nav class="nav"[^>]*>.*?)(<a href="[^"]*contact\.html" class="btn btn-light">)',lambda m:m.group(1)+menu(cur,page,prefix)+m.group(2),s,count=1,flags=re.S)
    return s

def translate(s,tr):
    keys=sorted(tr,key=len,reverse=True)
    for k in keys:
        v=tr[k]; ve=html.escape(v,quote=True)
        if '>'+k+'<' in s: s=s.replace('>'+k+'<','>'+ve+'<')
        if k in s: s=re.sub(r'>(\s*)'+re.escape(k)+r'(\s*)<',lambda m:'>'+m.group(1)+ve+m.group(2)+'<',s)
        s=s.replace('="'+k+'"','="'+ve+'"')
        s=s.replace("'"+k+"'","'"+v.replace("'","\\'")+"'")
    return s

def build():
    sm=open(os.path.join(ROOT,'sitemap.xml'),encoding='utf-8').read()
    allpages=['index.html']+re.findall(r'unicorn-site/([a-z0-9-]+\.html)</loc>',sm)
    for page in allpages:
        p=os.path.join(ROOT,page); s=open(p,encoding='utf-8').read()
        if '<nav class="nav"' not in s: continue
        s2=inject(s,'ar',page,'')
        if s2!=s: open(p,'w',encoding='utf-8').write(s2)
    for c,(lab,d,loc,pages) in LANGS.items():
        tr=json.load(open(os.path.join(ROOT,'_i18n',c+'.json'),encoding='utf-8'))
        os.makedirs(os.path.join(ROOT,c),exist_ok=True)
        for page in pages:
            s=strip_old(open(os.path.join(ROOT,page),encoding='utf-8').read())
            # page-specific whole-block overrides
            for ov in [os.path.join(ROOT,'_i18n',c+'.'+page+'.blocks.json'),os.path.join(ROOT,'_i18n',c+'._all.blocks.json')]:
              if os.path.exists(ov):
                for a,b in json.load(open(ov,encoding='utf-8')): s=s.replace(a,b)
            s=translate(s,tr)
            s=re.sub(r'<html lang="ar" dir="rtl"',lambda m:'<html lang="%s" dir="%s"'%(c,d),s,count=1)
            s=s.replace('content="ar_SA"','content="%s"'%loc)
            s=s.replace('"inLanguage": "ar"','"inLanguage": "%s"'%c)
            s=s.replace('&amp;hl=ar&amp;','&amp;hl=%s&amp;'%c)
            # paths: assets -> ../assets ; pages -> translated copy or ../page
            s=re.sub(r'(src|href|srcset|imagesrcset)="assets/',r'\1="../assets/',s)
            s=re.sub(r'(, )assets/',r'\1../assets/',s)
            s=re.sub(r'url\("assets/',r'url("../assets/',s)
            s=s.replace("IM='assets/","IM='../assets/")
            def link(m):
                f=m.group(2)
                return m.group(1)+('' if f in pages else '../')+f
            s=re.sub(r'(href=")([a-z0-9-]+\.html)',link,s)
            s=s.replace(BASE+page if page!='index.html' else 'href="'+BASE+'"', (BASE+c+'/'+page) if page!='index.html' else 'href="'+BASE+c+'/"')
            s=re.sub(r'(<link rel="canonical" href=")[^"]*"',lambda m:m.group(1)+url(c,page)+'"',s)
            s=re.sub(r'(<meta property="og:url" content=")[^"]*"',lambda m:m.group(1)+url(c,page)+'"',s)
            # JSON-LD WebPage name/description -> translated title/description
            t=re.search(r'<title>([^<]*)</title>',s).group(1)
            dm=re.search(r'<meta name="description" content="([^"]*)"',s)
            s=re.sub(r'("@type": "WebPage", "@id": "[^"]*", "url": "[^"]*", "name": ")[^"]*(", "description": ")[^"]*"',lambda m:m.group(1)+html.unescape(t)+m.group(2)+(html.unescape(dm.group(1)) if dm else '')+'"',s)
            s=re.sub(r'("@type": "WebPage", "@id": ")'+re.escape(url('',page))+'", "url": "'+re.escape(url('',page))+'"',lambda m:m.group(1)+url(c,page)+'", "url": "'+url(c,page)+'"',s)
            s=inject(s,c,page,'../')
            head=s[:s.find('</head>')]
            headleft=[x for x in re.findall(r'(?:<title>|content=")([^"<]*[\u0600-\u06FF][^"<]*)',re.sub(r'<script.*?</script>','',head,flags=re.S))]
            left=[t for t in re.findall(r'>([^<>]*[\u0600-\u06FF][^<>]*)<',re.sub(r'<script.*?</script>|<!--i18n-menu-->.*?<!--/i18n-menu-->','',s,flags=re.S))]
            open(os.path.join(ROOT,c,page),'w',encoding='utf-8').write(s)
            print(c,page,'untranslated:',left+headleft)
def sitemap():
    p=os.path.join(ROOT,'sitemap.xml'); sm=open(p,encoding='utf-8').read()
    sm=re.sub(r'\n?<!--i18n-->.*?<!--/i18n-->','',sm,flags=re.S)
    if 'xmlns:xhtml' not in sm:
        sm=sm.replace('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">')
    rows=[]
    for c,(lab,d,loc,pages) in LANGS.items():
        for page in pages:
            alt=''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>'%(h,u) for h,u in [('ar',url('',page))]+[(c2,url(c2,page)) for c2,v in LANGS.items() if page in v[3]])
            rows.append('  <url><loc>%s</loc>%s</url>'%(url(c,page),alt))
    sm=sm.replace('</urlset>','<!--i18n-->\n'+'\n'.join(rows)+'\n<!--/i18n-->\n</urlset>')
    open(p,'w',encoding='utf-8').write(sm)

if __name__=='__main__':
    build(); sitemap()
