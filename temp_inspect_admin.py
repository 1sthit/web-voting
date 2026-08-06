from pathlib import Path

path = Path('app/templates/pages/admin_dashboard.html')
text = path.read_text(encoding='utf-8')
start = text.find("app.innerHTML = '\n")
print('start', start)
end = text.find("';", start)
if end == -1:
    raise SystemExit('Closing quote not found')
print('end', end)
print(repr(text[end-50:end+20]))
lines = text.splitlines()
for i in range(45, 80):
    if i < len(lines):
        print(i+1, repr(lines[i]))
