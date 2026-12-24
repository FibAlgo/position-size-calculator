#!/usr/bin/env python3
"""Copies contracts.json into the page. A page opened with a double click cannot read other files."""
import json
import re
from pathlib import Path

here = Path(__file__).resolve().parent
page = here / 'position-size-calculator.html'
table = (here / 'contracts.json').read_text(encoding='utf-8')
json.loads(table)  # stops here if a comma is missing
text = re.sub(r'(<script type="application/json" id="contracts">\n).*?(</script>)', lambda m: m[1] + table + m[2],
              page.read_text(encoding='utf-8'), count=1, flags=re.S)
page.write_bytes(text.encode('utf-8'))
print('The page has the contracts of contracts.json.')
