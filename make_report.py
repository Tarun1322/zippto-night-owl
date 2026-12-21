# Builds reports/REPORT.md tables from pipeline output, so figures can't drift from the data.
import json, pandas as pd
r = json.load(open('data/cleaned/results.json'))
md = lambda d: '\n'.join(['| ' + ' | '.join(map(str, d.columns)) + ' |', '|' + '---|'*len(d.columns)] +
                         ['| ' + ' | '.join(map(str, x)) + ' |' for x in d.round(4).itertuples(index=False)])
read = lambda n: pd.read_csv(f'data/cleaned/{n}.csv')
ans = ''.join(f"\n### {k}. {a['title']}\n\n{md(pd.DataFrame(a['rows']))}\n\n```sql\n{a['sql']}\n```\n" for k, a in r['answers'].items())
text = open('reports/report_template.md').read()
for key, val in dict(FUNNEL=md(pd.DataFrame(r['facts']['funnel'], columns=['Step', 'Removed', 'Left'])), ECON=md(read('unit_economics')),
                     EXP=md(read('experiment')), WEEKLY=md(read('weekly')[['metric', 'free', 'control', 'lift_pct', 'p']]),
                     FC=md(read('forecast').round(0)), ANSWERS=ans, SCEN=md(read('fee_scenario').round(1))).items():
    text = text.replace('{{' + key + '}}', val)
open('reports/REPORT.md', 'w').write(text)
