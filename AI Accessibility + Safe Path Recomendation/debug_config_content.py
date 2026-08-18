from pathlib import Path
path = Path('config.py')
text = path.read_text(encoding='utf-8', errors='replace')
print('TEXT REPR:', repr(text))
print('LINES:')
for i, line in enumerate(text.splitlines(), 1):
    print(f'{i}: {repr(line)}')
bytes_data = path.read_bytes()
print('RAW BYTES:', bytes_data)
print('DECODED BYTES:', bytes_data.decode('utf-8', errors='replace'))
