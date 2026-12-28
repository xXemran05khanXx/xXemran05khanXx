"""Draws assets/activity.svg and activity-light.svg from the public contribution calendar (stdlib only)."""
import datetime as dt
import os
import re
import urllib.request

USER = os.environ.get('GITHUB_REPOSITORY_OWNER', 'xXemran05khanXx')


def streaks(counts):
    """(current, longest) runs of active days. A still-empty last day doesn't break the current run."""
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current = 0
    for n in reversed(counts if counts[-1] else counts[:-1]):
        if not n:
            break
        current += 1
    return current, longest


assert streaks([1, 1, 0, 1, 1, 1, 0]) == (3, 3) and streaks([1, 0, 0]) == (0, 1)

req = urllib.request.Request(f'https://github.com/users/{USER}/contributions', headers={'User-Agent': 'activity-card'})
page = urllib.request.urlopen(req, timeout=30).read().decode()
ids = {i: d for d, i in re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', page)}
tips = dict(re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)</tool-tip>', page))
# fail loudly if GitHub changes its markup, so the last good image is kept
assert len(ids) >= 360 and set(ids) <= set(tips), 'contribution calendar format changed'
days = {dt.date.fromisoformat(d): int(re.match(r'[\d,]+|No', tips[i]).group().replace(',', '').replace('No', '0'))
        for i, d in ids.items()}

today = max(days)
months = [((today.year * 12 + today.month - 1 - back) // 12, (today.month - 1 - back) % 12 + 1) for back in range(11, -1, -1)]
window = [days[d] for d in sorted(days) if (d.year, d.month) in months]
monthly = [sum(n for d, n in days.items() if (d.year, d.month) == m) for m in months]
current, longest = streaks(window)

PANEL = '#8B949E'  # used at low opacity, so the page shows through
THEMES = {  # file: (text, muted text, bar, best month)
    'activity': ('#F0F6FC', '#8B949E', '#2EA043', '#56D364'),
    'activity-light': ('#1F2328', '#59636E', '#2DA44E', '#116329'),
}


def text(x, y, s, size, fill, weight=400, anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def draw(name, TEXT, MUTED, BAR, PEAK):
    body = []
    tiles = [(sum(window), 'Contributions'), (sum(1 for n in window if n), 'Active days'),
             (current, 'Current streak, days'), (longest, 'Longest streak, days')]
    for i, (value, label) in enumerate(tiles):
        x = 32 + i * 288
        body += [f'<rect x="{x}" y="32" width="272" height="112" rx="12" fill="{PANEL}" fill-opacity=".08" stroke="{PANEL}" stroke-opacity=".2"/>',
                 text(x + 24, 92, f'{value:,}', 46, TEXT, 700), text(x + 24, 123, label, 18, MUTED)]

    body.append(text(32, 192, 'Contributions per month, last 12 months', 18, TEXT, 600))
    base, height, left, step = 372, 138, 88, 90
    top = max(4, -(-max(monthly) // 4) * 4)  # round the axis up to a multiple of 4
    for k in (0, 1, 2):
        y = base - height * k / 2
        body += [f'<path d="M{left - 8} {y}H1168" stroke="{PANEL}" stroke-opacity="{.4 if k == 0 else .18}"/>',
                 text(left - 20, y + 5, f'{top * k // 2:,}', 15, MUTED, 400, 'end')]
    peak = monthly.index(max(monthly))
    for i, ((year, month), n) in enumerate(zip(months, monthly)):
        cx = left + step * i + step / 2
        if n:
            h = max(height * n / top, 3)
            r = min(4, h)
            body.append(f'<path class="bar" style="animation-delay:{i * .05:.2f}s" fill="{PEAK if i == peak else BAR}" '
                        f'd="M{cx - 16} {base}v{-(h - r):.1f}q0 {-r} {r} {-r}h{32 - 2 * r}q{r} 0 {r} {r}V{base}z"/>')
            if i in (peak, 11):
                body.append(text(cx, f'{base - h - 9:.1f}', f'{n:,}', 16, TEXT, 600, 'middle'))
        body.append(text(cx, 398, dt.date(year, month, 1).strftime('%b'), 16, TEXT if i == 11 else MUTED, 400, 'middle'))

    label = f'Last 12 months: {sum(window)} contributions, {tiles[1][0]} active days, longest streak {longest} days'
    nl = '\n'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" role="img" aria-label="{label}">
<style>
text {{ font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; }}
.bar {{ transform-origin: 0 {base}px; animation: grow .7s cubic-bezier(.2,.8,.2,1) both; }}
@keyframes grow {{ from {{ transform: scaleY(0); }} }}
@media (prefers-reduced-motion: reduce) {{ .bar {{ animation: none; }} }}
</style>
<rect width="1200" height="420" rx="16" fill="{PANEL}" fill-opacity=".08"/>
{nl.join(body)}
</svg>
'''
    with open(f'assets/{name}.svg', 'w', encoding='utf-8', newline='\n') as f:
        f.write(svg)
    return label


for name, colours in THEMES.items():
    label = draw(name, *colours)
print(label)
