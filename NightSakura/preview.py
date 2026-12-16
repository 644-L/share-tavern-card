"""解开随包资源，生成仅在本机浏览的二十幕切换页。"""
from build import artwork, hud, d, js, out
from html import escape
import re,json

def unpack(x):
    if isinstance(x,dict):
        return {k:unpack(v) for k,v in x.items() if k!='$meta'}
    if isinstance(x,list):
        return [unpack(v) for v in x if v!='$__META_EXTENSIBLE__$']
    return x

def main():
    page=out/'preview'
    page.mkdir(parents=True,exist_ok=True)
    for key,body in artwork().items():
        if key.startswith('assets/hud-'):
            (page/key).parent.mkdir(exist_ok=True)
            (page/key).write_bytes(body)
    openings=[d['first_mes'],*d['alternate_greetings']]
    scenes=[unpack(json.loads(line.split('<initvar>')[1].split('</initvar>')[0])) for line in openings]
    intro=[re.sub(r'<!--.*?-->','',line.split('<initvar>')[0],flags=re.S).strip().replace('*','').replace('{{user}}','旅人') for line in openings]
    data=js([scenes,intro]).replace('<',r'\u003c')
    script="""<script>
const [scenes,prologues]=DATA;
let cursor=2;
window.getCurrentMessageId=()=>cursor;
window.Mvu={getMvuData:()=>({stat_data:structuredClone(scenes[cursor])})};
function selectOpening(){
 cursor=Number(document.getElementById('opening').value);
 document.getElementById('openingText').textContent=prologues[cursor].replace(/^## /,'').replaceAll('**','');
 refreshLiveHud(true);
 window.scrollTo(0,0);
}
window.addEventListener('load',selectOpening);
</script>""".replace('DATA',data)
    menu=''.join(f'<option value="{i}" {"selected" if i==2 else ""}>{i+1:02}　{escape(scenes[i]['剧情']['当前地点'])}</option>' for i in range(len(scenes)))
    toolbar="""<section style="padding:12px 4%;background:#201722;color:#f2d59f;font:16px/1.7 serif">
    <label>夜樱长卷 · 离线赏阅　<select style="padding:6px;color:inherit;background:#251926" id="opening" onchange="selectOpening()">MENU</select></label>
    <details><summary>展开开场白</summary><p id="openingText" style="white-space:pre-wrap"></p></details>
    <small>非官方同人作品 · AI 配图 · 仅展示开场初值，离线预览不会写入酒馆。</small></section>""".replace('MENU',menu)
    html=hud.split('\n',1)[1].rsplit(chr(96)*3,1)[0].replace('embeded://assets/','assets/')
    policy="""<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file: data: blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; frame-src 'self' data: blob:; base-uri 'none'; form-action 'none'">"""
    html=re.sub(r'<body[^>]*>',lambda m:m[0]+toolbar,html,count=1)
    html=html.replace('<head>','<head>'+policy+script,1)
    if 'embeded://' in html:raise ValueError('未解析的素材')
    (page/'index.html').write_bytes(html.encode())
    print(page/'index.html')
if __name__=='__main__':main()
