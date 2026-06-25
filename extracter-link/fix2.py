with open('scraper.py', 'r', encoding='utf-8') as f: c = f.read()
old_str = '                            print(f\x22\nNo FIR URLs found for:\nPolice Station: {station.label}\nDate: {date_str}\n\x22)'
new_str = '                            print(f\x22\\nNo FIR URLs found for:\\nPolice Station: {station.label}\\nDate: {date_str}\\n\x22)'
c = c.replace(old_str, new_str)
c = c.replace('el.value = \x27\x27\x5c; }', 'el.value = \x27\x27; }')
with open('scraper.py', 'w', encoding='utf-8') as f: f.write(c)
