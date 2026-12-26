"""Deterministic report rendering; uses statistics.json data only."""
import csv
import html
import json
from bisect import bisect_left
from pathlib import Path
from .analytics import CHALLENGE
from .gap_tables import CONTINENT_NAMES, gap_filters

REPORT_FILES = {'performance': 'performance_report.html', 'dxcc-gaps': 'dxcc_gap_report.html'}
AI_CLIENT_HELP = Path(__file__).with_name('connect_ai_client.html')
REPORT_LABELS = {'performance': 'Performance report', 'dxcc-gaps': 'DXCC gap analysis'}
REPORT_CREDIT = 'Andrzej Mazur, SP5GW, v1.0 December 2026'
PROJECT_URL = 'https://github.com/SP5GW/Log4OM_Analysis'

COLORS = {'total': '#62768F', 'worked': '#62768F', 'lotw': '#087F72',
          'qrz': '#435CC2', 'pending': '#D49A47'}

TABLE_DESCRIPTIONS = {
    'TABLE-001': ('Pending LoTW entities', 'Worked DXCC codes with no recorded LoTW confirmation, with callsign counts and latest contact dates.'),
    'TABLE-002': ('Pending QRZ entities', 'Worked DXCC codes with no recorded QRZ confirmation, with callsign counts and latest contact dates.'),
    'TABLE-003': ('Pending entity status by service', 'LoTW and QRZ status side by side for each worked entity pending on either service.'),
    'TABLE-004': ('Station performance overview', 'Total and year-to-date QSOs, comparable annual growth, and separate confirmation results for each service.'),
    'TABLE-005': ('Annual QSO activity', 'QSO volume, growth, and confirmation rates by UTC QSO year, including partial periods.'),
    'TABLE-006': ('Monthly QSO activity', 'QSO and confirmation counts and rates for the 12 complete UTC calendar months up to the analysis end. Counts reflect the selected date range.'),
    'TABLE-007': ('Confirmation summary by service', 'Confirmed, pending, and unknown-status QSO counts and confirmation rates for LoTW and QRZ.'),
    'TABLE-008': ('QSO activity by band', 'Logged QSOs and confirmation results for each band.'),
    'TABLE-009': ('DXCC progress by band', 'Distinct worked, confirmed, and pending DXCC codes for each band.'),
    'TABLE-010': ('QSO activity by mode', 'Logged QSOs and confirmation results grouped by mode as stored in the logbook.'),
    'TABLE-011': ('DXCC progress by continent', 'Worked, confirmed, and pending DXCC codes by continent. Assignments are provisional without a verified entity reference.'),
    'TABLE-012': ('Continental DXCC coverage', 'Confirmed codes as a share of eligible entities on each continent, using a verified reference.'),
    'TABLE-013': ('Pending band–entity confirmations', 'Worked band and DXCC code pairs with no recorded confirmation, listed separately for LoTW and QRZ.'),
    'TABLE-014': ('Data quality exceptions', 'Counts of logbook quality issues and missing reference data that affect interpretation.'),
    'TABLE-015': ('Unworked DXCC entities', 'Active reference entities with no QSO in the selected report dates, continent, and band.'),
    'CUMULATIVE-QSOS': ('Cumulative QSOs', 'Running total of logged QSOs by UTC QSO month within the selected cohort.'),
    'CUMULATIVE-DXCC': ('Cumulative worked DXCC', 'Running total of distinct worked DXCC codes by first QSO month within the selected cohort.'),
    'CONTINENT-BAND': ('DXCC by continent and band', 'Distinct worked and service-confirmed DXCC codes for each continent and band.'),
    'CUMULATIVE-CONFIRMED-CONTINENT': ('Cumulative confirmed DXCC by continent and band', 'Each entity enters its service total in the month of its earliest QSO with a recorded positive confirmation within the selected band or across all bands.'),
}

def export_tables(stats,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    files=[]
    for name,value in stats['tables'].items():
        groups=value.items() if isinstance(value,dict) else [(None,value)]
        for suffix,rows in groups:
            if not isinstance(rows,list): continue
            filename=name.lower()+(('_'+suffix) if suffix else '')+'.csv'
            keys=list(dict.fromkeys(k for row in rows for k in row)) if rows else []
            with (out/filename).open('w',newline='',encoding='utf-8') as f:
                writer=csv.DictWriter(f,fieldnames=keys); writer.writeheader()
                for r in rows: writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()})
            files.append(filename)
    return files

CHART_STYLE = {
    'font.family': 'DejaVu Sans',
    'font.size': 10,
    'text.color': '#172B41',
    'axes.titlecolor': '#172B41',
    'axes.labelcolor': '#485C72',
    'axes.labelpad': 9,
    'xtick.color': '#485C72',
    'ytick.color': '#485C72',
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'figure.facecolor': '#F7F9FC',
    'axes.facecolor': '#FFFFFF',
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.spines.left': False,
    'axes.spines.bottom': False,
    'grid.color': '#DDE5EF',
    'grid.linewidth': 0.8,
    'axes.axisbelow': True,
    'legend.frameon': False,
    'legend.fontsize': 9,
    'legend.handlelength': 2.4,
    'legend.columnspacing': 1.4,
    'lines.solid_capstyle': 'round',
}


def _style_chart(ax, title, *, title_pad=15):
    ax.set_title(title, loc='left', fontsize=15, fontweight='bold', pad=title_pad)
    ax.tick_params(length=0, pad=6)


def _smooth_monthly_progress(values, np):
    """Interpolate between samples without overshooting or changing their values."""
    values = np.asarray(values)
    fraction = np.linspace(0, 1, 16, endpoint=False)
    weight = fraction ** 2 * (3 - 2 * fraction)
    positions = np.arange(len(values) - 1)[:, None] + fraction
    counts = values[:-1, None] + np.diff(values)[:, None] * weight
    return np.append(positions.ravel(), len(values) - 1), np.append(counts.ravel(), values[-1])


def _dxcc_milestones(totals):
    """Group ARRL Mixed DXCC thresholds by their first observed crossing month."""
    thresholds = (100, 150, 200, 250, 275, 300, *range(305, totals[-1] + 1, 5))
    markers = {}
    for level in thresholds:
        if level > totals[-1]:
            break
        markers.setdefault(bisect_left(totals, level), []).append(level)
    return markers


def chart_all(stats,out,*,eager_variants=True, only=None):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter
    import numpy as np

    with plt.rc_context(CHART_STYLE):
        return _render_charts(stats, out, plt, np, StrMethodFormatter, eager_variants, only)


def chart_inventory(stats):
    tables = stats['tables']
    missing = {}
    if 'GRAPH-010' not in stats.get('chart_data', {}):
        missing['GRAPH-010'] = 'Regenerate the report to calculate DXCC confirmation progress'
    if not tables['TABLE-012']:
        missing['GRAPH-016'] = 'Verified DXCC reference not supplied'
    if reason := stats['unavailable'].get('GRAPH-017'):
        missing['GRAPH-017'] = reason
    elif 'GRAPH-017' not in stats.get('chart_data', {}):
        missing['GRAPH-017'] = 'Regenerate the report to calculate LoTW coverage'
    if not tables['CUMULATIVE-CONFIRMED-CONTINENT']:
        missing['GRAPH-018'] = 'No QSOs with valid dates in the selected cohort'
    chart_ids = [f'GRAPH-{index:03d}' for index in range(1, 21)]
    return [chart_id for chart_id in chart_ids if chart_id not in missing], missing


def _render_charts(stats, out, plt, np, number_formatter, eager_variants, only):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    t=stats['tables']; k=stats['kpis']; generated=[]; missing={}
    def format_axis(ax, horizontal=False, percentage=False):
        axis = ax.xaxis if horizontal else ax.yaxis
        axis.set_major_formatter(number_formatter('{x:,.0f}%' if percentage else '{x:,.0f}'))
        ax.grid(axis='x' if horizontal else 'y')

    def save(id,title,*,title_pad=15):
        ax = plt.gcf().axes[0]
        _style_chart(ax, title, title_pad=title_pad)
        plt.tight_layout(pad=1.6)
        plt.savefig(out/(id+'.png'),dpi=150,metadata={'Software':'Log4OM deterministic renderer'})
        plt.close();generated.append(id)
    def bars(rows,id,title,labels,fields,horizontal=False,percentage=False,count_fields=None):
        if only is not None and only != id:
            return
        fig,ax=plt.subplots(figsize=(max(8,len(rows)*.48) if not horizontal else 10,max(4,len(rows)*.32) if horizontal else 4.8))
        x=np.arange(len(rows));w=.8/max(1,len(fields))
        for i,(field,label,color) in enumerate(fields):
            vals=[r.get(field) or 0 for r in rows];positions=x-.4+w*(i+.5)
            if horizontal: ax.barh(positions,vals,height=w*.80,label=label,color=COLORS[color])
            else:
                series = ax.bar(positions,vals,width=w*.80,label=label,color=COLORS[color])
                if count_fields is not None:
                    for bar, row in zip(series, rows):
                        height = bar.get_height()
                        inside = height >= 94
                        ax.annotate(f'{row[count_fields[i]]:,}',
                                    (bar.get_x() + bar.get_width() / 2, height),
                                    xytext=(0, -4 if inside else 4), textcoords='offset points',
                                    ha='center', va='top' if inside else 'bottom',
                                    fontsize=9, fontweight='bold',
                                    color='#FFFFFF' if inside else '#172B41')
        if horizontal:ax.set_yticks(x,labels);ax.invert_yaxis();ax.set_xlabel('Count')
        else:
            ax.set_xticks(x,labels,rotation=35 if len(labels)>8 else 0,ha='right' if len(labels)>8 else 'center')
            ax.set_ylabel('Coverage' if count_fields is not None else 'Confirmation rate' if percentage else 'Count')
        if percentage:ax.set_ylim(0,100)
        format_axis(ax,horizontal,percentage)
        ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=len(fields), borderaxespad=0)
        save(id,title,title_pad=33)
    def lines(rows,id,title,xf,fields,percentage=False):
        if only is not None and only != id:
            return
        fig,ax=plt.subplots(figsize=(10,4.5));x=list(range(len(rows)))
        for field, label, color in fields:
            values = [row[field] if row.get(field) is not None else float('nan') for row in rows]
            ax.plot(x, values, marker='s' if color == 'qrz' else 'o',
                    markersize=4 if len(x) <= 24 else 0, linewidth=2.35,
                    linestyle='--' if color == 'qrz' else '-', label=label, color=COLORS[color])
        step = max(1, (len(x) + 10) // 11)
        ticks = sorted({*x[::step], *x[-1:]})
        ax.set_xticks(ticks, [str(rows[index][xf]) for index in ticks],
                      rotation=30 if len(ticks) > 6 else 0, ha='right' if len(ticks) > 6 else 'center')
        ax.set_ylabel('Rate (%)' if percentage else 'QSOs / entities')
        if percentage:ax.set_ylim(0,100)
        format_axis(ax,percentage=percentage)
        ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=len(fields), borderaxespad=0)
        save(id,title,title_pad=33)
    def heat(rows,id,title,rowfield,colfields,valuefields,annotations=None):
        if only is not None and only != id:
            return
        width = max(8, len(colfields) * .65 + 2) if annotations is not None else 8
        fig,ax=plt.subplots(figsize=(width,max(4,len(rows)*.32)))
        if not rows or not valuefields:
            ax.text(.5, .5, 'No matching data', ha='center', va='center', transform=ax.transAxes)
            ax.set_axis_off()
            save(id, title)
            return
        mat=np.array([[r.get(f) if r.get(f) is not None else np.nan for f in valuefields] for r in rows],dtype=float)
        if mat.size==0:mat=np.full((1,len(valuefields)),np.nan)
        palette = plt.get_cmap('Blues').with_extremes(bad='#EDF1F6') if annotations is not None else 'Blues'
        im=ax.imshow(np.ma.masked_invalid(mat),aspect='auto',vmin=0,vmax=100,
                     cmap=palette, interpolation='nearest')
        ax.set_xticks(range(len(colfields)),colfields);ax.set_yticks(range(len(rows)),[str(r[rowfield]) for r in rows])
        ax.set_xticks(np.arange(len(colfields) + 1) - .5, minor=True)
        ax.set_yticks(np.arange(len(rows) + 1) - .5, minor=True)
        ax.grid(which='minor', color='#FFFFFF', linewidth=1.5)
        ax.tick_params(which='minor', length=0)
        colorbar = fig.colorbar(im, ax=ax, label='Coverage (%)' if annotations is not None else '%',
                                fraction=.04, pad=.035)
        colorbar.outline.set_visible(False)
        colorbar.ax.tick_params(length=0)
        if annotations is not None:
            ax.set_xlabel('Band · Cell labels show confirmed / eligible active entities')
        for i in range(len(rows)):
            for j in range(len(valuefields)):
                if np.isfinite(mat[i,j]):
                    red, green, blue, _ = im.cmap(im.norm(mat[i,j]))
                    luminance = .2126*red + .7152*green + .0722*blue
                    label = annotations[i][j] if annotations is not None else f'{mat[i,j]:g}'
                    ax.text(j,i,label,ha='center',va='center',fontsize=8,
                            color='#FFFFFF' if luminance < .48 else '#172D43')
                elif annotations is not None:
                    ax.text(j,i,'N/A',ha='center',va='center',fontsize=8,color='#485C72')
        save(id,title)
    a=t['TABLE-005'];m=t['TABLE-006'];b=t['TABLE-008'];d=t['TABLE-009'];modes=t['TABLE-010'];c=t['TABLE-011']
    base=[('qsos','QSOs','total'),('lotw_confirmed','LoTW','lotw'),('qrz_confirmed','QRZ','qrz')]
    bars(a,'GRAPH-001','Annual QSO activity by QSO year',[str(r['year']) for r in a],base)
    lines(m,'GRAPH-002',f"Monthly QSO activity ({m[0]['month']} to {m[-1]['month']} UTC)",'month',base)
    lines(t['CUMULATIVE-QSOS'],'GRAPH-003','Cumulative logged QSOs by QSO month','month',[('qsos','QSOs','total')])
    lines(a,'GRAPH-004','Current confirmation status by QSO year','year',[('lotw_rate','LoTW %','lotw'),('qrz_rate','QRZ %','qrz')],True)
    for service,gid in [('lotw','GRAPH-005'),('qrz','GRAPH-006')]:
        if only is not None and only != gid:
            continue
        fig,ax=plt.subplots(figsize=(6,4));vals=[k[service+'_confirmed_qsos'],k[service+'_unconfirmed_qsos']]
        if sum(vals):
            wedges, _ = ax.pie(vals,colors=[COLORS[service],COLORS['pending']],startangle=90,
                               counterclock=False,wedgeprops={'width':.24,'edgecolor':fig.get_facecolor(),'linewidth':2})
            ax.text(0,.08,f"{k[service+'_qso_rate']:.1f}%",ha='center',va='center',fontsize=24,fontweight='bold')
            ax.text(0,-.17,'Confirmed',ha='center',va='center',color='#435970')
            ax.legend(wedges,[f'{vals[0]:,} confirmed',f'{vals[1]:,} without positive status'],
                      loc='upper center',bbox_to_anchor=(.5,-.02),ncol=2)
        else:ax.text(.5,.5,'No QSOs',ha='center',va='center')
        save(gid,service.upper()+' QSO confirmation distribution')
    # Selected-service graphs default to LoTW; never mix service statuses by stacking.
    if only is None or only == 'GRAPH-007':
        fig,ax=plt.subplots(figsize=(9,max(4,len(b)*.32))); y=np.arange(len(b))
        ax.barh(y,[r['lotw_confirmed'] for r in b],label='LoTW confirmed',color=COLORS['lotw'])
        ax.barh(y,[r['qsos']-r['lotw_confirmed'] for r in b],left=[r['lotw_confirmed'] for r in b],label='No LoTW positive status',color=COLORS['pending'])
        ax.set_yticks(y,[r['band'] for r in b]);ax.invert_yaxis();ax.set_xlabel('QSOs')
        format_axis(ax,horizontal=True);ax.legend();save('GRAPH-007','QSO status by band — LoTW')
    heat(b,'GRAPH-008','QSO confirmation rate by band',['band'][0],['LoTW %','QRZ %'],['lotw_rate','qrz_rate'])
    bars(d,'GRAPH-009','Worked and confirmed DXCC by band',[r['band'] for r in d],[('worked_dxcc','Worked','worked'),('lotw_confirmed','LoTW','lotw'),('qrz_confirmed','QRZ','qrz')])
    if reason := chart_inventory(stats)[1].get('GRAPH-010'):
        missing['GRAPH-010'] = reason
    elif only is None or only == 'GRAPH-010':
        progress = stats['chart_data']['GRAPH-010']
        fig, ax = plt.subplots(figsize=(10.5, 4.8))
        if progress:
            positions = range(len(progress))
            for field, label, color, style, width, order in (
                ('lotw_confirmed', 'LoTW confirmed', COLORS['lotw'], '-', 2.9, 3),
                ('qrz_confirmed', 'QRZ confirmed', COLORS['qrz'], '--', 2.7, 4),
                ('worked_dxcc', 'Worked DXCC', '#738397', ':', 1.8, 2),
            ):
                values = [row[field] for row in progress]
                curve_x, curve_y = _smooth_monthly_progress(values, np)
                ax.plot(curve_x, curve_y, linewidth=width, linestyle=style,
                        color=color, label=f'{label}  {values[-1]:,}', zorder=order,
                        marker='o' if len(progress) == 1 else None)
            lotw = [row['lotw_confirmed'] for row in progress]
            milestones = _dxcc_milestones(lotw)
            if milestones:
                ax.scatter(list(milestones), [lotw[index] for index in milestones],
                           marker='D', s=45, color='#D49A47', edgecolor='white', linewidth=1,
                           zorder=6, label='DXCC milestone')
                for index, (month, levels) in enumerate(milestones.items()):
                    ax.annotate(' / '.join(map(str, levels)), (month, lotw[month]),
                                xytext=(0, 10 + 9 * (index % 2)), textcoords='offset points',
                                ha='center', va='bottom', color='#785316', fontsize=9, weight='bold')
            step = max(1, (len(progress) + 10) // 11)
            ticks = sorted({*positions[::step], positions[-1]})
            ax.set_xticks(ticks, [progress[index]['month'] for index in ticks],
                          rotation=30 if len(ticks) > 6 else 0, ha='right' if len(ticks) > 6 else 'center')
            ax.margins(y=.12)
            ax.set_ylim(bottom=0)
            ax.set_ylabel('Distinct DXCC entities')
            ax.set_xlabel('UTC QSO month · Current logbook confirmations · Mixed DXCC thresholds')
            format_axis(ax)
            ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=4, borderaxespad=0)
        else:
            ax.text(.5, .5, 'No dated DXCC QSOs in the selected cohort', ha='center', va='center',
                    transform=ax.transAxes)
            ax.set_axis_off()
        save('GRAPH-010', 'DXCC Confirmation Progress', title_pad=33 if progress else 15)
    bars(modes,'GRAPH-011','QSO counts by stored mode',[r['mode'] for r in modes],base)
    bars(modes,'GRAPH-012','QSO confirmation rates by mode',[r['mode'] for r in modes],[('lotw_rate','LoTW','lotw'),('qrz_rate','QRZ','qrz')],percentage=True)
    arr=[{'band':r['band'],'pending':r['lotw_pending']} for r in d]
    bars(arr,'GRAPH-013','Outstanding band-entity pairs — LoTW',[r['band'] for r in arr],[('pending','Pending pairs','pending')],True)
    bars(c,'GRAPH-014','Worked and confirmed DXCC by continent',[r['continent'] for r in c],[('worked_dxcc','Worked','worked'),('lotw_confirmed','LoTW','lotw'),('qrz_confirmed','QRZ','qrz')])
    if only is None or only == 'GRAPH-015':
        fig,ax=plt.subplots(figsize=(9,5)); y=np.arange(len(c))
        ax.barh(y,[r['lotw_rate'] or 0 for r in c],color=COLORS['lotw'],label='Confirmed %')
        ax.barh(y,[100-(r['lotw_rate'] or 0) if r['worked_dxcc'] else 0 for r in c],left=[r['lotw_rate'] or 0 for r in c],color=COLORS['pending'],label='Pending %')
        ax.set_yticks(y,[r['continent'] for r in c]);ax.set_xlim(0,100);ax.invert_yaxis()
        format_axis(ax,horizontal=True,percentage=True);ax.legend()
        save('GRAPH-015','LoTW DXCC confirmation efficiency by continent')
    if t['TABLE-012']:
        coverage = t['TABLE-012']
        labels = [f"{row['continent']}\n{row['eligible_total']:,} eligible" for row in coverage]
        bars(coverage,'GRAPH-016','Continental DXCC coverage and confirmed counts',labels,
             [('lotw_coverage_rate','LoTW','lotw'),('qrz_coverage_rate','QRZ','qrz')],
             percentage=True,count_fields=('lotw_confirmed','qrz_confirmed'))
    else:missing['GRAPH-016']='Verified DXCC reference not supplied'
    if reason := chart_inventory(stats)[1].get('GRAPH-017'):
        missing['GRAPH-017'] = reason
    elif only is None or only == 'GRAPH-017':
        coverage_rows = stats['chart_data']['GRAPH-017']
        bandnames = list(dict.fromkeys(row['band'] for row in coverage_rows))
        indexed = {(row['continent'], row['band']): row for row in coverage_rows}
        rows, annotations = [], []
        for continent, name in CONTINENT_NAMES.items():
            cells = [indexed[continent, band] for band in bandnames]
            rows.append({'continent': name, **{cell['band']: cell['coverage_rate'] for cell in cells}})
            annotations.append([
                f"{cell['confirmed']}/{cell['eligible_total']}" if cell['eligible_total'] else 'N/A'
                for cell in cells
            ])
        heat(rows,'GRAPH-017','LoTW DXCC coverage by continent and band','continent',
             bandnames,bandnames,annotations)
    if only is None or only == 'GRAPH-018':
        variants = graph018_variants(t['CUMULATIVE-CONFIRMED-CONTINENT'])
        if variants:
            for chart_id, (continent, band, rows) in variants.items():
                if eager_variants or chart_id == 'GRAPH-018':
                    _draw_graph018(out / (chart_id + '.png'), continent, band, rows, plt, np, number_formatter)
            generated.append('GRAPH-018')
        else:
            missing['GRAPH-018'] = 'No QSOs with valid dates in the selected cohort'
    bars(c,'GRAPH-019','Pending DXCC by continent',[r['continent'] for r in c],[('lotw_pending','LoTW pending','lotw'),('qrz_pending','QRZ pending','qrz')],True)
    entries=[]
    for entry in b:
        entity=next((x for x in d if x['band']==entry['band']),None)
        entries.append({'band':entry['band'],'qso_rate':entry['lotw_rate'],'entity_rate':entity['lotw_rate'] if entity else None})
    heat(entries,'GRAPH-020','LoTW confirmation efficiency — QSO vs DXCC','band',['QSO %','DXCC %'],['qso_rate','entity_rate'])
    return generated,missing

def graph018_variants(cohort):
    if not cohort:
        return {}
    band_indices = {band: index for index, band in enumerate(dict.fromkeys(row['band'] for row in cohort))}
    variants = {}
    default_continent = cohort[0]['continent']
    for row in cohort:
        continent, band = row['continent'], row['band']
        chart_id = 'GRAPH-018' if continent == default_continent else f'GRAPH-018-{continent}'
        if band is not None:
            chart_id += f'-band-{band_indices[band]}'
        variants.setdefault(chart_id, (continent, band, []))[2].append(row)
    return variants


def _draw_graph018(path, continent, band, rows, plt, np, number_formatter):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    months = [row['month'] for row in rows]
    positions = range(len(months))
    step = max(1, (len(months) + 10) // 11)
    ticks = sorted({*positions[::step], positions[-1]})
    for service, label in (('lotw', 'LoTW'), ('qrz', 'QRZ')):
        counts = [row[service + '_confirmed'] for row in rows]
        curve_x, curve_y = _smooth_monthly_progress(counts, np)
        ax.plot(curve_x, curve_y, linewidth=2.2, color=COLORS[service],
                linestyle='-' if service == 'lotw' else '--',
                label=f'{label} ({counts[-1]:,})', marker='o' if len(months) == 1 else None)
    ax.set_xticks(ticks, [months[i] for i in ticks], rotation=30, ha='right')
    ax.set_ylim(bottom=0)
    ax.set_xlabel('UTC QSO month')
    ax.set_ylabel('Confirmed DXCC codes')
    ax.legend(loc='upper left', title='Latest totals')
    ax.yaxis.set_major_formatter(number_formatter('{x:,.0f}'))
    ax.grid(axis='y')
    band_label = band if band is not None else 'All bands'
    _style_chart(ax, f'{CONTINENT_NAMES[continent]} - cumulative DXCC by QSO month ({band_label})')
    fig.tight_layout(pad=1.6)
    fig.savefig(path, dpi=150, metadata={'Software':'Log4OM deterministic renderer'})
    plt.close(fig)


def render_graph018_variant(path, variant):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter
    import numpy as np

    with plt.rc_context(CHART_STYLE):
        _draw_graph018(path, *variant, plt, np, StrMethodFormatter)


def render_unworked_entities(rows, bands):
    def option(value, label):
        return f'<option value="{html.escape(value)}">{html.escape(label)}</option>'

    continents = option('', 'All continents') + ''.join(
        option(code, name) for code, name in CONTINENT_NAMES.items() if code != 'Unknown'
    )
    band_options = ''.join(option(band, band) for band in ['All bands', *bands])
    values = [[row[key] for key in ('band', 'continent', 'dxcc', 'entity_name')] for row in rows]
    data = json.dumps(values, ensure_ascii=False).replace('<', '\\u003c')
    return (
        f'<label>Continent <select id="unworked-continent">{continents}</select></label> '
        f'<label>Band <select id="unworked-band">{band_options}</select></label>'
        '<p id="unworked-count" role="status"></p>'
        '<div class="scroll"><table id="unworked-results"><thead><tr>'
        '<th scope="col">Continent</th><th scope="col">DXCC code</th><th scope="col">Entity</th>'
        '</tr></thead><tbody></tbody></table></div>'
        '<noscript><p>Use the CSV download to view all continent and band results.</p></noscript>'
        f'<script type="application/json" id="unworked-data">{data}</script>'
        '''<script>
        {
            const continent = document.getElementById("unworked-continent");
            const band = document.getElementById("unworked-band");
            const table = document.getElementById("unworked-results");
            const count = document.getElementById("unworked-count");
            const rows = JSON.parse(document.getElementById("unworked-data").textContent);
            function updateUnworked() {
                const matches = rows.filter(row =>
                    row[0] === band.value && (!continent.value || row[1] === continent.value));
                const result = document.createDocumentFragment();
                for (const [, code, dxcc, entity] of matches) {
                    const row = document.createElement("tr");
                    for (const value of [code, dxcc, entity]) row.insertCell().textContent = value;
                    result.append(row);
                }
                table.tBodies[0].replaceChildren(result);
                table.hidden = matches.length === 0;
                count.textContent = matches.length
                    ? `${matches.length.toLocaleString()} unworked DXCC entities`
                    : "No unworked DXCC entities for this selection.";
            }
            continent.addEventListener("change", updateUnworked);
            band.addEventListener("change", updateUnworked);
            updateUnworked();
        }
        </script>'''
    )


def render_challenge(report):
    if not report:
        return '<p>Challenge matrix and callsign follow-up require an active DXCC reference.</p>'
    if not report['bands']:
        return '<p>No Challenge bands selected.</p>'
    template = Path(__file__).with_name('challenge.html').read_text(encoding='utf8')
    data = json.dumps(report, ensure_ascii=False).replace('<', '\\u003c')
    return template.replace('__REGION_NAMES__', json.dumps(CONTINENT_NAMES)).replace('__CHALLENGE_DATA__', data)


def render_dxcc_gaps(stats):
    tables = stats['tables']
    unavailable = stats['unavailable'].get('TABLE-015')
    bands = stats['metadata']['unworked_dxcc_bands']
    defaults = gap_filters(stats)
    payload = {
        'unworked': tables['TABLE-015'],
        'allPending': {'lotw': tables['TABLE-001'], 'qrz': tables['TABLE-002']},
        'bandPending': tables['TABLE-013'],
        'summaryBands': ['All bands', *(band for band in CHALLENGE if band in bands)],
        'unworkedAvailable': unavailable is None,
    }
    data = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c')
    def filter_controls(prefix, legend):
        selected_band, selected_continent = defaults[f'{prefix}-band'], defaults[f'{prefix}-continent']
        continents = ''.join(
            f'<option value="{code}"{" selected" if code == selected_continent else ""}>{name}</option>'
            for code, name in [('', 'All continents'), *CONTINENT_NAMES.items()]
        )
        band_options = ''.join(
            f'<option{" selected" if band == selected_band else ""}>{html.escape(band)}</option>'
            for band in ['All bands', *bands]
        )
        return (
            f'<fieldset><legend>{legend}</legend>'
            f'<label>Band <select id="{prefix}-band">{band_options}</select></label> '
            f'<label>Continent <select id="{prefix}-continent">{continents}</select></label></fieldset>'
        )

    note = (f'<p class="warn">{html.escape(unavailable)}. Pending confirmations use provisional continent assignments.</p>'
            if unavailable else '')
    return (
        '<main><p><a href="statistics.json">Statistics JSON</a></p>'
        '<h2>DXCC gaps by band and continent</h2>'
        '<p>Unworked entities are active reference entities with no QSO in the selected scope. '
        'In each pending list, All bands shows entities without a recorded confirmation on any band '
        'in the report. Select a band to see confirmations missing on that band.</p>'
        f'{note}'
        '<section><h2>Unworked DXCC entities</h2>'
        f'{filter_controls("gap", "Filter unworked entities")}'
        '<p><a href="tables/table-015.csv" download>Download unworked entities CSV</a></p>'
        '<div id="gap-unworked"></div></section>'
        '<section><h2>Pending LoTW confirmations</h2>'
        f'{filter_controls("gap-lotw", "Filter LoTW confirmations")}'
        '<p><a href="tables/table-001.csv" download>All-band CSV</a> · '
        '<a href="tables/table-013_lotw.csv" download>Band-by-band CSV</a></p><div id="gap-lotw"></div></section>'
        '<section><h2>Pending QRZ confirmations</h2>'
        f'{filter_controls("gap-qrz", "Filter QRZ confirmations")}'
        '<p><a href="tables/table-002.csv" download>All-band CSV</a> · '
        '<a href="tables/table-013_qrz.csv" download>Band-by-band CSV</a></p><div id="gap-qrz"></div></section>'
        '<h2>Gap overview</h2><p>The overview uses the continent selected under Unworked DXCC entities. '
        'Select a band here to see its unworked entities.</p>'
        '<div id="gap-overview"></div>'
        + render_challenge(stats.get('challenge_gaps')) +

        '<noscript><p>Enable JavaScript to use the gap filters, or download the CSV files above.</p></noscript>'
        f'<script type="application/json" id="gap-data">{data}</script>'
        '''<script>
        {
            const data = JSON.parse(document.getElementById("gap-data").textContent);
            const band = document.getElementById("gap-band");
            const continent = document.getElementById("gap-continent");
            const basic = ["Continent", "DXCC code", "Entity"];
            const entity = row => [row.continent, row.dxcc, row.entity_name];
            function unworked(scope) {
                return data.unworked.filter(row => row.band === scope &&
                    (!continent.value || row.continent === continent.value));
            }
            function pending(service, scope, region) {
                const rows = scope === "All bands" ? data.allPending[service] :
                    data.bandPending[service].filter(row => row.band === scope);
                return rows.filter(row => !region || row.continent === region);
            }
            function showTable(id, headings, rows, emptyMessage) {
                const container = document.getElementById(id);
                if (!rows.length) {
                    container.textContent = emptyMessage;
                    return;
                }
                const scroll = document.createElement("div");
                scroll.className = "scroll";
                const table = document.createElement("table");
                const header = table.createTHead().insertRow();
                for (const label of headings) {
                    const cell = document.createElement("th");
                    cell.scope = "col";
                    cell.textContent = label;
                    header.append(cell);
                }
                const body = table.createTBody();
                for (const values of rows) {
                    const row = body.insertRow();
                    for (const value of values) {
                        const cell = row.insertCell();
                        if (value instanceof Node) cell.append(value);
                        else cell.textContent = value;
                    }
                }
                scroll.append(table);
                container.replaceChildren(scroll);
            }
            function overviewRow(scope) {
                const select = document.createElement("button");
                select.type = "button";
                select.textContent = scope;
                select.setAttribute("aria-pressed", String(band.value === scope));
                select.addEventListener("click", () => { band.value = scope; updateUnworked(); band.focus(); });
                return [select, data.unworkedAvailable ? unworked(scope).length : "Unavailable",
                        pending("lotw", scope, continent.value).length,
                        pending("qrz", scope, continent.value).length];
            }
            function updateUnworked() {
                const scope = band.value;
                const summaryBands = data.summaryBands.includes(scope) ? data.summaryBands :
                    [...data.summaryBands, scope];
                showTable("gap-overview", ["Band", "Unworked", "LoTW pending", "QRZ pending"],
                          summaryBands.map(overviewRow));
                showTable("gap-unworked", basic, unworked(scope).map(entity),
                          data.unworkedAvailable ? "No unworked entities for this selection." :
                          "A verified DXCC reference is required to list unworked entities.");
            }
            for (const service of ["lotw", "qrz"]) {
                const serviceBand = document.getElementById("gap-" + service + "-band");
                const serviceContinent = document.getElementById("gap-" + service + "-continent");
                function updatePending() {
                    const rows = pending(service, serviceBand.value, serviceContinent.value).sort((a, b) =>
                        (b.latest_qso_utc || "").localeCompare(a.latest_qso_utc || ""));
                    showTable("gap-" + service, [...basic, "Callsigns", "QSOs", "Latest QSO (UTC)"],
                              rows.map(row => [...entity(row), row.callsigns.join(", "),
                                               row.qso_count, row.latest_qso_utc || "N/A"]),
                              "No pending confirmations for this selection.");
                }
                serviceBand.addEventListener("change", updatePending);
                serviceContinent.addEventListener("change", updatePending);
                updatePending();
            }
            band.addEventListener("change", updateUnworked);
            continent.addEventListener("change", updateUnworked);
            updateUnworked();
        }
        </script></main>'''
    )


def render_html(stats,out,chart_ids,missing,files,*,date_action='http://127.0.0.1:8765/',
                snapshot_token=None, view='performance', desktop=False):
    out=Path(out)
    def esc(x):return html.escape(str(x))
    def tab(rows):
        if not rows:return '<p>No matching records in this report.</p>'
        headers=list(rows[0]);body=['<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>']
        for r in rows:body.append('<tr>'+''.join('<td>'+esc(', '.join(map(str,r.get(x))) if isinstance(r.get(x),list) else ('N/A' if r.get(x) is None else r.get(x)))+'</td>' for x in headers)+'</tr>')
        body.append('</tbody></table></div>');return ''.join(body)
    parts=['''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Log4OM deterministic analytics</title><style>body{font-family:system-ui,sans-serif;max-width:1250px;margin:auto;padding:2rem;color:#203043;background:#f8fafc}h1,h2{color:#12314c}.meta{background:#e8eef4;padding:1rem;border-radius:8px}.scroll{overflow-x:auto;margin:1rem 0}table{border-collapse:collapse;font-size:.86rem;background:white}td,th{padding:.5rem .7rem;border-bottom:1px solid #ddd;text-align:left;white-space:nowrap}th{background:#e8eef4}img{width:100%;max-width:980px;background:white;border:1px solid #eee;margin:10px 0}.warn{color:#925300}a{color:#235a89}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}.tile{background:white;padding:1rem;border-radius:10px;border:1px solid #ddd}.tile strong{font-size:1.55rem}</style></head><body>''']
    k=stats['kpis'];met=stats['metadata']
    parts[0] = parts[0].replace('</head>', '''<style>
        .report-nav { display: flex; flex-wrap: wrap; gap: .5rem; margin-bottom: 1rem; }
        .report-nav a {
            padding: .5rem .85rem;
            border: 1px solid #b7c8d8;
            border-radius: .4rem;
            background: white;
        }
        .report-nav a[aria-current="page"] { color: white; background: #12314c; font-weight: 600; }
        .report-nav .report-help { align-self: center; padding: .25rem .4rem; border: 0;
                                  background: transparent; font-size: .9rem; }
        .report-nav button { font: inherit; color: #235a89; padding: .5rem .85rem;
                             border: 1px solid #b7c8d8; border-radius: .4rem; background: white;
                             cursor: pointer; }
        #pdf-progress-panel { margin-bottom: 1rem; }
        #pdf-progress { display: block; width: min(100%, 28rem); height: 1.15rem; accent-color: #235a89; }
        #pdf-progress[hidden] { display: none; }
        #pdf-status { margin: .35rem 0 0; }
        .report-controls ~ .report-controls { margin-top: .65rem; }
        .snapshot-source { margin: .75rem 0 0; }
    </style></head>''')
    parts[0] = parts[0].replace('</head>', '''<style>
        .chart-image img { box-sizing: border-box; }
        .confirmation-charts {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 1rem;
            width: 100%;
            max-width: 980px;
        }
    </style></head>''')
    gap_report = view == 'dxcc-gaps'
    title = 'Standard DXCC gap analysis report' if gap_report else 'Log4OM station performance'
    view_field = '<input type="hidden" name="view" value="dxcc-gaps">' if gap_report else ''
    reset_link = date_action + ('?view=dxcc-gaps' if gap_report else '')
    if met.get('station_callsigns'):
        title = f"{', '.join(met['station_callsigns'])} - {title}"
    parts[0] = parts[0].replace('<title>Log4OM deterministic analytics</title>', f'<title>{esc(title)}</title>')
    if met['reference_filename']:
        reference_note = f"DXCC reference: {met['reference_filename']}"
    else:
        reference_note = 'Continental counts are provisional without a verified reference.'
    parts.append(f'<h1>{esc(title)}</h1>')
    parts.append('<p><small>Powered by Codex</small></p>')
    parts.append(f'<p class="report-credit">{esc(REPORT_CREDIT)} · <a href="{esc(PROJECT_URL)}">GitHub</a></p>')
    # Each pair of sibling files shares the same snapshot and date scope.
    parts.append('<nav class="report-nav" aria-label="Reports">')
    for report_view, filename in REPORT_FILES.items():
        current = ' aria-current="page"' if report_view == view else ''
        parts.append(f'<a href="{filename}"{current}>{REPORT_LABELS[report_view]}</a>')
    parts.append(f'<a class="report-help" href="{AI_CLIENT_HELP.name}">Connect an AI client</a>')
    if snapshot_token is not None:
        parts.append(f'<button type="button" id="save-report-pdf" data-token="{esc(snapshot_token)}">Save report PDF</button>')
        if desktop:
            parts.append(f'<button type="button" id="exit-app" data-token="{esc(snapshot_token)}">Exit app</button>')
    parts.append('</nav>')
    if snapshot_token is not None:
        parts.append('''<div id="pdf-progress-panel" hidden>
            <progress id="pdf-progress" max="100" value="0" aria-label="PDF export progress"></progress>
            <p id="pdf-status" role="status"></p>
        </div>
        <script>
        {
            const button = document.getElementById("save-report-pdf");
            const panel = document.getElementById("pdf-progress-panel");
            const progress = document.getElementById("pdf-progress");
            const status = document.getElementById("pdf-status");
            let state = "idle";
            let downloadWhenReady = false;
            let revision = 0;
            let timer;
            let selection = "";

            function selectedGapFilters() {
                const filters = new URLSearchParams();
                for (const prefix of ["gap", "gap-lotw", "gap-qrz"]) {
                    for (const field of ["band", "continent"]) {
                        const id = prefix + "-" + field;
                        const select = document.getElementById(id);
                        if (select) filters.set(id, select.value);
                    }
                }
                return filters.toString();
            }

            async function request(action) {
                const response = await fetch("pdf/" + action + (selection ? "?" + selection : ""), {
                    method: action === "status" ? "GET" : "POST",
                    headers: {"X-Log4OM-Snapshot-Token": button.dataset.token}
                });
                if (!response.ok) throw new Error();
                return response.json();
            }

            function present(result, version) {
                if (version !== revision) return;
                state = result.state;
                const running = state === "running";
                button.textContent = running ? "Cancel PDF" : "Save report PDF";
                progress.hidden = !running;
                panel.hidden = state === "idle";
                if (running) {
                    progress.value = result.percent;
                    status.textContent = result.percent + "% · " + result.message;
                    timer = setTimeout(() => poll(version), 600);
                } else if (state === "ready") {
                    status.textContent = "PDF ready. Select Save report PDF to download it.";
                    if (downloadWhenReady) {
                        downloadWhenReady = false;
                        const link = document.createElement("a");
                        link.href = result.download;
                        link.download = "Log4OM-report.pdf";
                        document.body.append(link);
                        link.click();
                        link.remove();
                        status.textContent = "PDF download started.";
                    }
                } else if (state === "cancelled") {
                    status.textContent = "PDF export cancelled.";
                } else if (state === "failed") {
                    status.textContent = "Could not create the PDF. Try again.";
                }
            }

            async function poll(version) {
                try {
                    present(await request("status"), version);
                } catch {
                    if (version === revision && state === "running") {
                        status.textContent = "Could not read PDF progress. Retrying…";
                        timer = setTimeout(() => poll(version), 1200);
                    }
                }
            }

            button.addEventListener("click", async () => {
                const action = state === "running" ? "cancel" : "start";
                const version = ++revision;
                clearTimeout(timer);
                button.disabled = true;
                downloadWhenReady = action === "start";
                panel.hidden = false;
                if (downloadWhenReady) {
                    selection = selectedGapFilters();
                    progress.hidden = false;
                    progress.value = 0;
                }
                status.textContent = downloadWhenReady ? "Starting PDF export…" : "Cancelling PDF export…";
                try {
                    present(await request(action), version);
                } catch {
                    status.textContent = "Could not " + action + " the PDF export. Try again.";
                    if (state === "running") timer = setTimeout(() => poll(version), 1200);
                } finally {
                    button.disabled = false;
                }
            });
            document.addEventListener("DOMContentLoaded", () => {
                selection = selectedGapFilters();
                poll(revision);
            });
        }
        </script>''')
    if snapshot_token is not None and desktop:
        parts.append('''<p id="exit-status" role="status" hidden></p>
        <script>
        {
            const button = document.getElementById("exit-app");
            const status = document.getElementById("exit-status");
            button.addEventListener("click", async () => {
                button.disabled = true;
                status.hidden = false;
                status.textContent = "Closing Log4OM Analysis…";
                try {
                    const response = await fetch("/exit-app", {
                        method: "POST",
                        headers: {"X-Log4OM-Snapshot-Token": button.dataset.token}
                    });
                    if (!response.ok) throw new Error();
                } catch {
                    status.textContent = "Could not close the app. You can close the window instead.";
                    button.disabled = false;
                }
            });
        }
        </script>''')
    bounds = met['qso_date_bounds']
    if bounds['oldest']:
        start = (met['filters']['start_utc'] or bounds['oldest'])[:10]
        end = met.get('selected_end_date') or bounds['newest'][:10]
        parts.append(
            f'<form id="analysis-dates" action="{esc(date_action)}" method="get" class="meta report-controls">'
            f'{view_field}'
            '<fieldset><legend>Analysis date range</legend>'
            f'<label>Start date (UTC) <input type="date" name="start" value="{esc(start)}" required></label> '
            f'<label>End date (UTC) <input type="date" name="end" value="{esc(end)}" required></label> '
            f'<button type="submit">Apply dates</button> <a href="{esc(reset_link)}">Reset dates</a>'
            '<p id="analysis-status" role="status" hidden></p></fieldset></form>'
            '''<script>
            {
                const form = document.getElementById("analysis-dates");
                const button = form.querySelector("button");
                const status = document.getElementById("analysis-status");
                form.addEventListener("submit", event => {
                    event.preventDefault();
                    button.disabled = true;
                    button.textContent = "Recalculating...";
                    status.hidden = false;
                    status.textContent = "Recalculating the full report for the selected dates. Please wait.";
                    requestAnimationFrame(() => requestAnimationFrame(() => form.submit()));
                });
                window.addEventListener("pageshow", () => {
                    button.disabled = false;
                    button.textContent = "Apply dates";
                    status.hidden = true;
                });
            }
            </script>'''
        )
    else:
        parts.append('<p>No valid QSO dates are available for filtering.</p>')
    cutoff_label = met['cutoff_utc'] + (' (automatic)' if met.get('cutoff_mode') == 'automatic' else '')
    source_summary = (
        f'<p class="snapshot-source">Source: {esc(met["source_database"])} | '
        f'Snapshot SHA-256: {esc(met["snapshot_sha256"])}<br>'
        f'Original Log4OM database: {esc(met.get("original_database_path") or "Copy origin unavailable")}<br>'
        f'Cutoff: {esc(cutoff_label)} | Engine: {esc(met["analytics_version"])}<br>'
        f'{esc(reference_note)}</p>'
    )
    if snapshot_token is None:
        parts.append(f'<form class="meta report-controls" action="{esc(date_action)}#refresh-snapshot">'
                     f'{view_field}'
                     '<fieldset><legend>Database snapshot</legend>'
                     '<button type="submit">Refresh analysis snapshot</button> '
                     '<small>Opens the local report service.</small>'
                     f'{source_summary}</fieldset></form>')
    else:
        parts.append(
            '<div class="meta report-controls"><fieldset><legend>Database snapshot</legend>'
            f'<button type="button" id="refresh-snapshot" data-token="{esc(snapshot_token)}">'
            'Refresh analysis snapshot</button><p id="snapshot-status" role="status" hidden></p>'
            f'{source_summary}</fieldset></div>'
            '''<script>
            {
                const button = document.getElementById("refresh-snapshot");
                const status = document.getElementById("snapshot-status");
                button.addEventListener("click", async () => {
                    button.disabled = true;
                    status.hidden = false;
                    status.textContent = "Refreshing the Log4OM snapshot and recalculating the report...";
                    try {
                        const response = await fetch("/refresh-snapshot", {
                            method: "POST",
                            headers: {
                                "X-Log4OM-Snapshot-Token": button.dataset.token,
                                "X-Log4OM-Report": window.location.pathname.split("/")[1],
                                "X-Log4OM-View": window.location.pathname.endsWith("/dxcc_gap_report.html")
                                    ? "dxcc-gaps" : "performance",
                            },
                        });
                        const json = response.headers.get("content-type")?.includes("application/json");
                        const result = json ? await response.json() : {};
                        if (!response.ok) {
                            throw new Error(result.error || "Reload the local report and try again.");
                        }
                        window.location.assign(result.report_url);
                    } catch (error) {
                        status.textContent = "Snapshot refresh failed. " + error.message;
                        button.disabled = false;
                    }
                });
            }
            </script>'''
        )
    if gap_report:
        parts.append(render_dxcc_gaps(stats))
        parts.append('</body></html>')
        (out / REPORT_FILES[view]).write_text(''.join(parts), encoding='utf-8')
        return
    parts.append('<div class="grid">')
    tiles = [
        ('Logged QSOs', 'total_qsos'),
        ('Worked DXCC', 'worked_dxcc'),
        ('LoTW Challenge Total', 'lotw_confirmed_challenge_pairs'),
        ('LoTW confirmed QSOs', 'lotw_confirmed_qsos'),
        ('QRZ confirmed QSOs', 'qrz_confirmed_qsos'),
        ('LoTW confirmed DXCC', 'lotw_confirmed_dxcc'),
        ('QRZ confirmed DXCC', 'qrz_confirmed_dxcc'),
    ]
    for label, key in tiles:
        parts.append(f'<div class="tile">{esc(label)}<p><strong>{esc(k[key])}</strong></p></div>')
    parts.append('</div><p><small>LoTW Challenge Total counts confirmed band–entity pairs recorded in this logbook.</small></p>'
                 '<nav aria-label="Report sections"><a href="#charts">Charts</a> · '
                 '<a href="#tables">Tables and CSV downloads</a> · '
                 '<a href="#TABLE-015">Unworked DXCC</a></nav><h2 id="charts">Charts</h2>')
    paired_confirmations = 'GRAPH-005' in chart_ids and 'GRAPH-006' in chart_ids
    for chart_id in chart_ids:
        if paired_confirmations and chart_id == 'GRAPH-005':
            parts.append('<div class="confirmation-charts">')
        parts.append(f'<section><h3>{esc(chart_id)}</h3>')
        if chart_id == 'GRAPH-018':
            cohort = stats['tables']['CUMULATIVE-CONFIRMED-CONTINENT']
            continents = dict.fromkeys(row['continent'] for row in cohort)
            bands = dict.fromkeys(row['band'] for row in cohort)
            parts.append('<label>Continent <select id="graph-018-continent">')
            for index, continent in enumerate(continents):
                filename = 'GRAPH-018' if index == 0 else f'GRAPH-018-{continent}'
                parts.append(f'<option value="{esc(filename)}">{esc(CONTINENT_NAMES[continent])}</option>')
            parts.append('</select></label> <label>Band <select id="graph-018-band">')
            for index, band in enumerate(bands):
                suffix = '' if band is None else f'-band-{index}'
                label = 'All bands' if band is None else band
                parts.append(f'<option value="{suffix}">{esc(label)}</option>')
            parts.append('</select></label>')
        parts.append(f'<div class="chart-image" style="min-height: min(250px, 30vw)">'
                     f'<p role="status">Loading {esc(chart_id)}...</p>'
                     f'<button type="button" class="chart-retry" hidden>Retry chart</button>'
                     f'<img id="image-{esc(chart_id)}" src="charts/{esc(chart_id)}.png" loading="lazy" '
                     'style="opacity:0" alt="Analytics chart"></div>')
        if chart_id == 'GRAPH-018':
            parts.append('''<script>
                {
                    const continent = document.getElementById("graph-018-continent");
                    const band = document.getElementById("graph-018-band");
                    const chart = document.getElementById("image-GRAPH-018");
                    function showSelection() {
                        chart.dispatchEvent(new Event("chartpending"));
                        chart.src = "charts/" + continent.value + band.value + ".png";
                        chart.alt = "Cumulative DXCC by QSO month, " +
                            continent.selectedOptions[0].text + ", " + band.selectedOptions[0].text;
                    }
                    continent.addEventListener("change", showSelection);
                    band.addEventListener("change", showSelection);
                }
                </script>''')
        parts.append('</section>')
        if paired_confirmations and chart_id == 'GRAPH-006':
            parts.append('</div>')
    parts.append('''<script>
        for (const container of document.querySelectorAll(".chart-image")) {
            const image = container.querySelector("img");
            const status = container.querySelector('[role="status"]');
            const retry = container.querySelector("button");
            const pending = status.textContent;
            function loading() {
                status.textContent = pending;
                status.hidden = false;
                retry.hidden = true;
                image.style.opacity = "0";
            }
            function loaded() {
                image.style.opacity = "1";
                status.hidden = true;
                retry.hidden = true;
            }
            function failed() {
                status.textContent = "This chart could not load.";
                status.hidden = false;
                retry.hidden = false;
            }
            image.addEventListener("chartpending", loading);
            image.addEventListener("load", loaded);
            image.addEventListener("error", failed);
            retry.addEventListener("click", () => {
                loading();
                const url = new URL(image.src);
                url.searchParams.set("retry", Date.now());
                image.src = url.href;
            });
            if (image.complete) {
                if (image.naturalWidth) loaded();
                else failed();
            }
        }
    </script>''')
    if missing:parts.append('<h2>Unavailable charts</h2><p class="warn">'+esc('; '.join(f'{a}: {b}' for a,b in missing.items()))+'</p>')
    parts.append('<h2 id="tables">Tables</h2>')
    for name,rows in stats['tables'].items():
        title, description = TABLE_DESCRIPTIONS[name]
        parts.append(f'<details id="{esc(name)}"><summary><strong>{esc(title)}</strong> <small>({esc(name)})</small></summary>')
        parts.append(f'<p>{esc(description)}</p>')
        table_files = [file for file in files if file == f'{name.lower()}.csv' or file.startswith(f'{name.lower()}_')]
        for file in table_files:
            parts.append(f'<p><a href="tables/{esc(file)}" download>Download {esc(file)}</a></p>')
        if isinstance(rows,dict):
            for service,rs in rows.items():parts.append('<h3>'+esc(service.upper())+'</h3>'+tab(rs))
        elif not rows and name in stats['unavailable']:
            parts.append(f'<p class="warn">{esc(stats["unavailable"][name])}</p>')
        elif name == 'TABLE-015':
            parts.append(render_unworked_entities(rows, met['unworked_dxcc_bands']))
        else:parts.append(tab(rows))
        parts.append('</details>')
    parts.append('<p>All source statistics and downloadable tables: <a href="statistics.json">statistics.json</a>; CSV exports in <code>tables/</code>.</p></body></html>')
    (out / REPORT_FILES[view]).write_text(''.join(parts), encoding='utf-8')
