"""Publish a title-only English index. Keep the RSS data and original links intact."""
import json, sys
from pathlib import Path
from hashlib import sha256

def key(item):
    return sha256((item['url']+'\n'+item['title']).encode()).hexdigest()

def run(model):
    items=json.loads(Path('_site/nachrichten.json').read_text())['items']
    import weather_news as wx
    reports=json.loads(wx.public.read_text()) if wx.public.exists() else []
    path=Path('web-cache/headlines-en.json')
    old=json.loads(path.read_text()) if path.exists() else {}
    ids={key(a):a['title'] for a in items}
    energy=set(ids)
    ids.update({key(r):r["title"] for r in reports if not r.get("en")})
    todo=[i for i in ids if not old.get(i)]
    if todo and model:
        import ctranslate2, sentencepiece
        sp=sentencepiece.SentencePieceProcessor(model_file=str(model/'sentencepiece.model'))
        engine=ctranslate2.Translator(str(model/'model'),device='cpu',compute_type='int8',intra_threads=2)
        for start in range(0,len(todo),16):
            batch=todo[start:start+16]
            texts=[sp.encode(ids[i],out_type=str) for i in batch]
            translations=engine.translate_batch(texts,beam_size=4,max_decoding_length=190)
            for i,t in zip(batch,translations):
                old[i]=sp.decode(t.hypotheses[0]).strip()
    result={i:old[i] for i in ids if old.get(i)}
    for row in reports:
        if result.get(key(row)):row['en']=result[key(row)]
    if reports:wx.save(reports)
    print('English headlines',len(result),'of',len(ids))
    text=json.dumps(result,ensure_ascii=False)
    path.write_text(text)
    Path('_site/headlines-en.json').write_text(json.dumps([[ids[i],t] for i,t in result.items() if i in energy],ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
