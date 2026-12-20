"""Generate the public profile cards using only Python's standard library."""
import calendar
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

USER = 'NaufalArdiansyah12'
API = 'https://api.github.com'
CARDS = Path(__file__).resolve().parent / 'cards'
INK, WHITE = '#111116', '#faf9f4'
LIME, PINK, LILAC, ORANGE, BLUE = '#dcff44', '#ff74ac', '#c3b4ff', '#ff7039', '#3732ff'


def fetch(url):
    headers = {'User-Agent': 'Naufal-profile', 'Accept-Language': 'en-US'}
    if url.startswith(API + '/') and os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return response.read().decode()


def api(path, **params):
    return json.loads(fetch(API + path + '?' + urlencode(params)))


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if 'data-date' in attr and 'id' in attr:
            self.dates[attr['id']] = attr['data-date']
        if tag == 'tool-tip':
            self.tooltip = attr.get('for')

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tooltip = None

    def handle_data(self, data):
        match = re.match(r'(No|[0-9,]+) contributions? on ', data.strip())
        if self.tooltip and match:
            value = match[1].replace(',', '')
            self.counts[self.tooltip] = 0 if value == 'No' else int(value)

    def days(self, start, end):
        mapped = {day: self.counts[key] for key, day in self.dates.items()
                  if key in self.counts}
        dates = [start + timedelta(days=i) for i in range((end-start).days+1)]
        # Missing dates are an error, never silently publish a zero calendar.
        return {day: mapped[day.isoformat()] for day in dates}


def search(kind, query, page=1):
    data = api('/search/' + kind, q=query, per_page=100, page=page)
    if data['incomplete_results']:
        raise ValueError('Incomplete GitHub search')
    return data


def collect(today):
    start = today.replace(month=1, day=1)
    span = f'{start}..{today}'
    parser = Calendar()
    parser.feed(fetch(f'https://github.com/users/{USER}/contributions?from={start}&to={today}'))
    days = parser.days(start, today)
    user = api('/users/' + USER)
    repos = []
    page = 1
    while True:
        batch = api(f'/users/{USER}/repos', type='owner', per_page=100, page=page)
        repos.extend(r for r in batch if not r['fork'] and not r['private'])
        if len(batch) < 100:
            break
        page += 1
    commits = Counter()
    query = f'author:{USER} author-date:{span} is:public'
    first = search('commits', query)
    # GitHub Search only exposes the first 1,000 results.
    if first['total_count'] > 1000:
        for repo in repos:
            count = search('commits', query + ' repo:' + repo['full_name'])['total_count']
            if count:
                commits[repo['name']] = count
    else:
        names = {r['full_name'] for r in repos}
        for page in range(1, (first['total_count'] + 99)//100 + 1):
            batch = first if page == 1 else search('commits', query, page)
            for item in batch['items']:
                repo = item['repository']
                if repo['full_name'] in names:
                    commits[repo['name']] += 1
    def prs(field):
        return search('issues', f'is:pr is:public {field}:{USER} created:{span}')['total_count']
    return days, repos, user['followers'], commits, prs('author'), prs('reviewed-by')


def summarize(days):
    months, weekdays = [0]*12, [0]*7
    longest = current = active = 0
    for day, count in sorted(days.items()):
        months[day.month-1] += count
        weekdays[day.weekday()] += count
        current = current + 1 if count else 0
        longest = max(current, longest)
        active += bool(count)
    return months, weekdays, longest, current, active


def box(x, y, w, h, color, radius=24):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>'


def text(x, y, value, size, color=INK, mono=False, right=False, width=None):
    value = str(value)
    if width:
        size = min(size, int(width / (max(1,len(value)) * .67)))
    font = 'monospace' if mono else 'Arial, sans-serif'
    anchor = 'end' if right else 'start'
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" '
            f'font-size="{size}" text-anchor="{anchor}">{escape(value)}</text>')


def svg(height, elements):
    body = '\n'.join(elements)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" '
            f'viewBox="0 0 1000 {height}"><g font-weight="bold">\n{body}\n</g></svg>\n')


def render(days, repos, followers, commits, opened, reviewed):
    end = max(days)
    months, weekdays, longest, current, active = summarize(days)
    best = max(days, key=days.get)
    total = sum(months)
    stars = sum(r['stargazers_count'] for r in repos)
    languages = Counter(r['language'] for r in repos if r['language'])
    ranking = languages.most_common(4)
    if len(languages) > 4:
        ranking.append(('Other', sum(languages.values())-sum(n for _, n in ranking)))
    s = [box(0,0,1000,976,INK), box(20,20,588,322,LIME), box(624,20,356,322,PINK),
         text(48,68,'CONTRIBUTIONS',25,INK,True), text(44,185,f'{total:,}',119,width=520),
         text(650,68,'LONGEST STREAK',25,INK,True), text(644,191,longest,126),
         text(650,239,'day in a row' if longest == 1 else 'days in a row',34),
         text(650,306,f'CURRENT  /  {current} DAY' + ('' if current == 1 else 'S'),22,INK,True)]
    for i, count in enumerate(months):
        h = max(5, round(79*count/max(1,max(months))))
        x = 49 + i*45
        s.extend([box(x,283-h,33,h,INK if count and count==max(months) else '#a4be31',4),
                  text(x+9,316,calendar.month_abbr[i+1][0],22,INK,True)])
    tiles = [
        ('BEST MONTH', calendar.month_abbr[months.index(max(months))+1] if total else '—',
         f'{max(months)} contributions', LILAC),
        ('BEST DAY', calendar.day_abbr[weekdays.index(max(weekdays))] if total else '—',
         f'{max(weekdays)} contributions', ORANGE),
        ('STARS', stars, f'{len(repos)} public repos', BLUE)]
    for i,(title, value, detail, bg) in enumerate(tiles):
        x, fg = 20+325*i, WHITE if i == 2 else INK
        s.extend([box(x,358,310,230,bg), text(x+24,405,title,24,fg,True),
                  text(x+20,512,value,91,fg,width=260), text(x+24,559,detail,23,fg)])
    s.extend([text(38,653,'TOP LANGUAGES',24,WHITE,True),
              text(960,653,'BY PRIMARY REPO LANGUAGE',19,LILAC,True,True)])
    x = 38
    for i,(lang,n) in enumerate(ranking):
        color = [LIME,PINK,LILAC,ORANGE,'#8091ff'][i]
        share = n/sum(languages.values())
        w = round(924*share)
        s.append(box(x,682,max(1,w-3),30,color,5))
        x += w
        left = 38 + (i%3)*313
        row = 762 + (i//3)*48
        s.extend([box(left,row-18,18,18,color,5),
                  text(left+30,row,f'{lang} {share:.0%}',25,WHITE,width=267)])
    s.extend([box(38,856,924,2,'#46464e',0),text(38,918,'ACTIVITY',23,LIME,True),
              text(962,918,end.strftime('01 JAN – %d %b %Y').upper(),23,WHITE,True,True)])
    top = sorted(commits.items(),key=lambda pair:(-pair[1], pair[0]))[:4]
    t = [box(0,0,1000,875,INK),text(36,63,'TOP REPOS',26,WHITE,True),
         text(963,63,'BY PUBLIC COMMITS',21,LILAC,True,True)]
    for i,(name,n) in enumerate(top):
        x,y = 20+488*(i%2),96+143*(i//2)
        color = [LIME,PINK,LILAC,ORANGE][i]
        label = name if len(name)<=24 else name[:23]+'…'
        t.extend([box(x,y,472,127,'#23232b'),text(x+22,y+47,label,33,WHITE,width=425),
                  text(x+22,y+97,f'{n} COMMITS' if n!=1 else '1 COMMIT',21,color,True),
                  box(x+194,y+81,246,15,'#41414a',6),
                  box(x+194,y+81,max(4,round(246*n/top[0][1])),15,color,6)])
    if not top:
        t.append(text(40,191,'No public commits yet',32,WHITE))
    metrics = [(active,'Active days'),(opened,'PRs opened'),(reviewed,'PRs reviewed'),
               (followers,'Followers'),(len(repos),'Public repos'),(max(days.values()),
               best.strftime('Peak · %d %b') if total else 'Peak day')]
    for i,(value,label) in enumerate(metrics):
        x,y = 20+325*(i%3),384+155*(i//3)
        t.extend([box(x,y,310,140,'#23232b'),text(x+22,y+73,value,61,LIME,width=260),
                  text(x+22,y+114,label,26,WHITE)])
    weekend = sum(weekdays[5:])
    style = ('Getting started' if not total else
             'Weekend builder' if weekend * 2 >= total else
             'Weekday builder' if weekend * 5 <= total else 'All-week builder')
    t.extend([box(20,695,960,160,LILAC), text(46,740,'CODING RHYTHM',22,INK,True),
              text(44,811,style,48),text(950,756,f'{total-weekend} weekday',28,INK,False,True),
              text(950,802,f'{weekend} weekend',28,INK,False,True)])
    return svg(976,s), svg(875,t)


def contribution_graph(days):
    """Use one column per Sunday-based week and keep future dates empty."""
    end = max(days)
    jan = end.replace(month=1, day=1)
    offset = jan.isoweekday() % 7
    colors = ['#32323f', LILAC, PINK, ORANGE, LIME]
    elements = [
        box(0, 0, 1000, 352, INK),
        text(36, 55, 'CONTRIBUTIONS', 26, WHITE, True),
        text(962, 55, end.strftime('%d %b %Y').upper(), 22, LIME, True, True),
    ]
    for month in range(1, 13):
        first = jan.replace(month=month)
        col = ((first-jan).days + offset) // 7
        elements.append(text(43+17*col, 106, calendar.month_abbr[month], 20, WHITE, True))
    for day, count in sorted(days.items()):
        col, row = divmod((day-jan).days + offset, 7)
        cell = box(43+17*col, 126+17*row, 14, 14, colors[min(count, 4)], 3)
        elements.append(f'<g><title>{day}: {count}</title>{cell}</g>')
    elements.append(text(42, 307, f'{sum(days.values())} contributions', 27, WHITE))
    for i, color in enumerate(colors):
        x = 600 + 74*i
        elements.extend([box(x, 289, 19, 19, color, 4),
                         text(x+26, 306, '4+' if i == 4 else i, 20, WHITE, True)])

    # Follow the full calendar in a continuous serpentine loop.
    # The return segment runs outside the grid so the snake never jumps.
    points = [(50 if (r + side) % 2 == 0 else 951, 133 + r*17)
              for r in range(7) for side in (0, 1)]
    points.extend([(975, 235), (975, 261), (24, 261), (24, 133)])
    route = 'M' + ' L'.join(f'{x-50} {y-133}' for x, y in points) + ' Z'
    length = sum(abs(x-u)+abs(y-v) for (x,y),(u,v)
                 in zip(points, points[1:]+points[:1]))
    elements.extend([
        '<style>@media (prefers-reduced-motion: reduce){.snake{display:none}}</style>',
        '<g class="snake" transform="translate(50 133)">',
        f'<path d="{route}" fill="none" stroke="{LIME}" stroke-width="12" '
        f'stroke-linecap="round" stroke-dashoffset="92" stroke-dasharray="92 {length-92}">'
        f'<animate attributeName="stroke-dashoffset" from="92" to="{92-length}" '
        'dur="48s" repeatCount="indefinite"/></path>',
        f'<g><animateMotion path="{route}" dur="48s" repeatCount="indefinite" rotate="auto"/>',
        box(-10, -10, 23, 20, LIME, 7),
        '<circle cx="6" cy="-4" r="2.3"/><circle cx="6" cy="4" r="2.3"/></g></g>'
    ])
    return svg(352, elements)


if __name__ == '__main__':
    today = datetime.now(ZoneInfo('Asia/Jakarta')).date()
    data = collect(today)
    stats, activity = render(*data)
    graph = contribution_graph(data[0])
    (CARDS/'contributions.svg').write_text(graph, encoding='utf-8')
    (CARDS/'stats.svg').write_text(stats,encoding='utf-8')
    (CARDS/'activity.svg').write_text(activity,encoding='utf-8')
