from pathlib import Path
path = Path('app/templates/pages/admin_dashboard.html')
text = path.read_text(encoding='utf-8')
lines = text.splitlines()
print('total lines:', len(lines))
for idx in [54, 55, 56, 57, 58, 59]:
    if idx < len(lines):
        print('line', idx+1, lines[idx][:300])
        print('...')
        print(repr(lines[idx][-50:]))
    else:
        print('line', idx+1, 'out of range')
