from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import shutil
import subprocess
import pdfplumber

BASE = Path('D:/Nguyen Ngoc Anh/HUST/2026.1/QTDL')
OUT = Path(__file__).resolve().parent / 'slide-review'
OUT.mkdir(exist_ok=True)
FILES = ['1._introduction_en_2.8m.pdf', '2.2_hdfs_en_4.6m.pdf',
 '3.2_oltp_and_olap_en_4.2m.pdf', '3.3_data_lake_en_5.2m.pdf',
 '4_data_integration_and_preprocessing_en_3.8m.pdf',
 '5.1_exploratory_analysis_en_8.4m.pdf', '6._introduction_to_data_visualization_5.3m.pdf',
 '7._visual_model_&_visual_encoding-converted_3.4m.pdf', '8._graphical_perception_10.9m.pdf',
 '10._visualization_for_table_data_9.8m.pdf', '11._principles_of_figure_design_11.5m.pdf']
poppler = Path(shutil.which('pdftoppm')).parent
keywords = re.compile(r'bar chart|bar graph|histogram|box.?plot|scatter|heat.?map|line chart|line graph|parallel coord|scatterplot matr|pie chart|donut|tree.?map|node.?link|network|small multiple|stacked|density plot|strip plot|violin|bubble|matrix|brushing|linking|interaction|horizon|time.?series|ordinal|nominal|position|length|area|color|colour|logarithm|distribution|correlation|roll.up|drill.down|slice|dice|cube|dimension|measure|pipeline', re.I)

def extract(name):
    path=BASE/name
    exe=poppler/'pdftotext.exe'
    if exe.exists():
        txt=subprocess.check_output([str(exe), '-layout', str(path), '-'], encoding='utf-8')
        pages=txt.split('\f')
        if not pages[-1].strip(): pages.pop()
    else:
        with pdfplumber.open(path) as pdf:
            pages=[p.extract_text() or '' for p in pdf.pages]
    result={'file':name, 'path':str(path), 'pages':pages}
    (OUT/(name+'.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    hits=[]
    for i,p in enumerate(pages,1):
        lines=[l.strip() for l in p.splitlines() if l.strip()]
        matches=[l for l in lines if keywords.search(l)]
        if matches:hits.append({'page':i, 'title':' | '.join(lines[:2]),'hits':matches[:5]})
    return {'file':name,'pages':len(pages),'hits':hits}

with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(extract,FILES))
(OUT/'catalog.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
for r in results:
    print(r['file'], 'PAGES',r['pages'])
    for h in r['hits']:
        print(h['page'],h['title'][:125], ' :: ', ' | '.join(h['hits'])[:230])
