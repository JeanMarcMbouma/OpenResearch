"""Static structural checks only. No browser, network or live bank."""
from html.parser import HTMLParser
from pathlib import Path


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
        self.styles=[]
        self.policy=False

    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
        assert tag in ("html head meta title style body main header span h1 p aside strong "
                       "section article small h2 details summary footer").split()
        for key,value in attrs:
            assert key in ("lang","name","charset","content","http-equiv","class","aria-label")
        if tag=="meta" and dict(attrs).get("http-equiv")=="Content-Security-Policy":
            assert set(v.strip() for v in dict(attrs)["content"].split(";"))=={
                "default-src 'none'","style-src 'unsafe-inline'","form-action 'none'","base-uri 'none'"}
            self.policy=True
        if tag=="style":
            assert self.policy

    def handle_data(self,text):
        if self.tags and self.tags[-1]=="style":
            self.styles.append(text.lower())


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    page=Check()
    page.feed((Path(__file__).resolve().parents[1]/"Banking-Rehearsal.html").read_text(encoding="utf8"))
    page.close()
    assert page.tags.count("details")==page.tags.count("summary")==8
    assert page.tags.count("article")==4 and page.policy
    assert all(k not in "".join(page.styles) for k in ("url(","@import","http:","https:"))
    print("PASS static rehearsal structure | 4 cases | 8 answers | no inputs, scripts, links or remote assets")
