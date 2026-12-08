#!/usr/bin/env python3
"""Flag authoring commentary in UAT Visuals cells. Read-only; stdlib only."""
import argparse,json,re,sys,zipfile,posixpath
from xml.etree import ElementTree as ET

NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
RULES=[
 ('capture_metadata',r'\b(?:chrome|safari|firefox|edge)\s+live\s+preview\b|\b(?:desktop|mobile)\s+captures?\s*:|\b(?:screenshots?|visuals?)\s+(?:were\s+)?captured\b|\b(?:captured|capture date)\s+(?:in|on|at)\b'),
 ('production_commentary',r'\b(?:focused views? show|these are visual references|not (?:recorded )?UAT passes|(?:authoring|outputting|generating|rendering) (?:the )?(?:excel|workbook|artifact)|(?:source|reference)[ -]backed|tester[ -]ready|AI[ -]generated)\b'),
 ('blanket_disclaimer',r'\blive\s+.{0,100}\b(?:may|can)\s+(?:vary|change|differ)\b|\b(?:prices|reviews|wording|eligibility)\s+may\s+(?:vary|change)\b'),
]

def findings(text):
 return [rule for rule,pattern in RULES if re.search(pattern,text,re.I)]

def read_visuals(path, sheet_name="Visuals"):
 with zipfile.ZipFile(path) as z:
  book=ET.fromstring(z.read('xl/workbook.xml'))
  sheet=next((s for s in book.find('s:sheets',NS) if s.get('name')==sheet_name),None)
  if sheet is None:raise ValueError('Workbook has no '+sheet_name+' sheet')
  rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
  target=next(x.get('Target') for x in rels if x.get('Id')==sheet.get('{'+R+'}id'))
  name=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
  strings=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   strings=[''.join(t.text or '' for t in x.iter('{'+NS['s']+'}t')) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  result=[]
  for c in ET.fromstring(z.read(name)).findall('.//s:sheetData/s:row/s:c',NS):
   value=c.findtext('s:v',default='',namespaces=NS)
   if c.get('t')=='s':value=strings[int(value)] if value else ''
   elif c.get('t')=='inlineStr':value=''.join(t.text or '' for t in c.iter('{'+NS['s']+'}t'))
   if value.strip():result.append({'cell':c.get('r'),'text':value})
  return result

def self_test():
 examples=[
  ('Chrome live preview, 22 October 2026. Focused views show badge hierarchy and colour state. Live names, prices, reviews and eligibility may vary. Desktop captures: 1728px viewport. Mobile captures: 390px viewport. These are visual references, not recorded UAT passes.',True),
  ('Screenshots were captured in Chrome on 22 October 2026.',True),
  ('Live wording may vary.',True),
  ('D1 | Listing: Chalk Pink shows the badge; Graphite does not.',False),
  ('M1 | Product page: Mocha with Popular This Week',False),
  ('Check that Popular This Week sits below the reviews and above the colour options.',False),
  ('Use Chrome to open the preview link before checking this state.',False),
  ('The offer ends on 22 October 2026.',False),
  ('Design reference: compare badge placement only. The live page uses a cream background.',False),
  ('No screenshots are available. Use the expected results in the test tabs.',False),
 ]
 for text,expected in examples:assert bool(findings(text))==expected,(text,findings(text))
 print(json.dumps({'self_test':'passed','cases':len(examples)}))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('workbook',nargs='?');p.add_argument('--self-test',action='store_true');a=p.parse_args()
 if a.self_test:self_test();return 0
 if not a.workbook:p.error('workbook is required')
 with zipfile.ZipFile(a.workbook) as z:
  book=ET.fromstring(z.read('xl/workbook.xml'))
  names=[s.get('name') for s in book.find('s:sheets',NS) if s.get('name')=='Visuals' or s.get('name').endswith(' Visuals')]
 if not names:raise ValueError('Workbook has no visual reference tabs')
 cells=[dict(c,sheet=name) for name in names for c in read_visuals(a.workbook,name)]
 issues=[dict(c,rules=findings(c['text'])) for c in cells if findings(c['text'])]
 print(json.dumps({'status':'fail' if issues else 'pass','sheets':names,'cells':cells,'findings':issues,'semantic_review_required':True},indent=2,ensure_ascii=False))
 return 1 if issues else 0
if __name__=='__main__':sys.exit(main())
