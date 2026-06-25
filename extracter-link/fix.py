with open('scraper.py', 'r', encoding='utf-8') as f: c = f.read()
c = c.replace('        print(f\x22\nURL Saved:\n{url}\nTotal URLs Saved: {len(self.seen_urls)}\n\x22)', '        print(f\x22\\nURL Saved:\\n{url}\\nTotal URLs Saved: {len(self.seen_urls)}\\n\x22)')
with open('scraper.py', 'w', encoding='utf-8') as f: f.write(c)
