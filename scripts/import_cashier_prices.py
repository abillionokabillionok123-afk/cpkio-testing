"""Import explicit numeric prices from the supplied DOCX; python-docx is needed only for import."""
import argparse,json,hashlib
from pathlib import Path
from docx import Document
p=argparse.ArgumentParser();p.add_argument('document');p.add_argument('--output',default='cashier-prices.json');a=p.parse_args()
items=[];seen=set();skipped=0
for ti,table in enumerate(Document(a.document).tables):
 for ri,row in enumerate(table.rows):
  cells=[' '.join(c.text.split()) for c in row.cells]
  if len(cells)<7 or not cells[0].isdigit():continue
  name,category,price=cells[1:4]
  if not name or not price.isdigit():skipped+=1;continue
  key=(name,category)
  if key in seen:raise ValueError('Duplicate price position: '+repr(key))
  seen.add(key);items.append(dict(id='PRICE-'+hashlib.sha256((name+'|'+category).encode()).hexdigest()[:12],name=name,category=category,price=int(price),source_table=ti+1,source_row=ri+1))
assert len(items)>=15
version=hashlib.sha256(json.dumps(items,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
Path(a.output).write_text(json.dumps(dict(version='prices-'+version,source=Path(a.document).name,items=items),ensure_ascii=False,indent=2))
print('Imported',len(items),'prices; omitted',skipped,'rows without explicit numeric prices')
