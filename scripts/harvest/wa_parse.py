"""Parse WDFW game-harvest special permit pages into {hunt number: [(name, {column: value})]}."""
import re,html,json,sys
def blocks(fn):
    return blocks_from_html(open(fn).read())
def blocks_from_html(s):
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',s,flags=re.S)
    t=html.unescape(re.sub(r'<[^>]+>','|',t));parts=[x.strip() for x in t.split('|') if x.strip()]
    out={};i=0
    while i<len(parts):
        m=re.match(r'^(\d{4})\s*-\s*(.+)$',parts[i])
        if m:
            j=i+1;hd=[]
            while j<len(parts) and not re.match(r'^[\d,.%-]+$',parts[j]) and not re.match(r'^\d{4}\s*-',parts[j]): hd.append(parts[j]);j+=1
            vals=parts[j:j+len(hd)]
            if hd and len(vals)==len(hd) and all(re.match(r'^[\d,.%-]+$',v) for v in vals):
                out.setdefault(m.group(1),[]).append((m.group(2),dict(zip(hd,vals))))
            i=j+len(hd)
        else: i+=1
    return out
if __name__=='__main__':
    for f in sys.argv[1:]:
        b=blocks(f);print(f,len(b));k=list(b)[:2];[print(x,b[x]) for x in k]
