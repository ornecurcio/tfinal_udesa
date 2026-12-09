#!/usr/bin/env python3
"""Genera las figuras de la tesis desde las cuatro quincenas auditadas; no optimiza."""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
from matplotlib.patches import Patch, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name('analisis.json')
OUT = ROOT / 'figuras/evaluacion_final'
COLORS = {'Senior': '#246596', 'SemiSenior': '#267d72', 'Initial': '#a35b14'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def miles(x, pos=None):
    return f'{x:,.0f}'.replace(',', '.')


def save(fig, name):
    for ext in ('png', 'svg'):
        fig.savefig(OUT / f'{name}.{ext}', dpi=240, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def main():
    data = json.loads(SOURCE.read_text())
    assert data['auditoria'] == 'satisfactoria'
    for relative, expected in data['fuentes_sha256'].items():
        assert sha(ROOT / relative) == expected, relative
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.labelcolor': '#222222', 'text.color': '#222222',
                         'svg.hashsalt': 'buceo-evaluacion-final'})
    rows = data['periodos']
    x = [r['periodo'] for r in rows]

    fig, ax = plt.subplots(figsize=(9.2, 4.6), layout='constrained')
    for category, marker in zip(COLORS, ['o', 's', '^']):
        y = [r['por_categoria'][category]['dispersion'] for r in rows]
        ax.plot(x, y, marker=marker, color=COLORS[category], label=category,
                linewidth=2, markersize=6)
    total = [r['dispersion_acumulada'] for r in rows]
    ax.plot(x, total, marker='D', color='#333333', linewidth=2, linestyle='--', label='Suma de rangos (V)')
    for i, y in zip(x, total):
        ax.annotate(miles(y), (i,y), xytext=(0,9), textcoords='offset points', ha='center', fontsize=10)
    ax.set(title='Dispersión del ingreso acumulado', ylabel='Rango dentro de la categoría (THB)',
           xlabel='Quincena de la secuencia', xticks=x, xticklabels=[f'real{i}' for i in x],
           ylim=(0,3150), xlim=(.85,4.15))
    ax.yaxis.set_major_formatter(FuncFormatter(miles))
    ax.grid(axis='y', color='#dddddd', linewidth=.6)
    ax.set_axisbelow(True)
    ax.legend(ncols=2, loc='upper right', frameon=False)
    save(fig, 'fig02_dispersion_acumulada')

    people = sorted(data['instructores'], key=lambda i: (list(COLORS).index(data['instructores'][i]['categoria']), int(''.join(filter(str.isdigit,i)))))
    values = [data['instructores'][i]['acumulado'] for i in people]
    categories = [data['instructores'][i]['categoria'] for i in people]
    fig, ax = plt.subplots(figsize=(9.2,6.2),layout='constrained')
    bars = ax.barh(people, values, color=[COLORS[c] for c in categories],height=.66)
    ax.invert_yaxis()
    ax.bar_label(bars,labels=[miles(v) for v in values],padding=5,fontsize=9)
    ax.set(title='Ingreso acumulado al cierre de real4', xlabel='Remuneración reconocida en cuatro quincenas (THB)',xlim=(0,126000))
    ax.xaxis.set_major_locator(MultipleLocator(20000))
    ax.xaxis.set_major_formatter(FuncFormatter(miles))
    ax.grid(axis='x',color='#dddddd',linewidth=.6)
    ax.set_axisbelow(True)
    ax.legend(handles=[Patch(facecolor=c,label=k) for k,c in COLORS.items()],loc='lower right',frameon=False)
    save(fig,'fig03_ingresos_acumulados')

    initials = ['I1','I2','I3','I4']
    matrix = np.array([[r['dias_mentoria'][i] for r in rows] for i in initials])
    target = data['parametros']['meta_mentoria']
    fig, ax = plt.subplots(figsize=(8.4,3.9),layout='constrained')
    im=ax.imshow(matrix,cmap='Blues',vmin=0,vmax=12,aspect='auto')
    ax.set(title=f'Días de mentoría por Initial — meta flexible: {target}',
           xticks=range(4),xticklabels=[f'real{i}' for i in x],yticks=range(4),yticklabels=initials)
    ax.set_xlabel('Quincena de la secuencia')
    for (i,j),v in np.ndenumerate(matrix):
        label=f'{v}*' if v<target else str(v)
        ax.text(j,i,label,ha='center',va='center',fontsize=14,fontweight='bold',color='white' if v>=7 else '#163146')
        if v<target:
            ax.add_patch(Rectangle((j-.48,i-.48),.96,.96,fill=False,edgecolor='#b34616',linewidth=2.4))
    ax.set_xticks(np.arange(-.5,4,1),minor=True)
    ax.set_yticks(np.arange(-.5,4,1),minor=True)
    ax.grid(which='minor',color='white',linewidth=2)
    ax.tick_params(which='minor',bottom=False,left=False)
    fig.colorbar(im,ax=ax,label='Días dentro de la quincena',ticks=[0,3,6,9,12])
    fig.text(.02,-.025,'* I1 en real4: dos días; déficit de un día respecto de la meta flexible.',fontsize=10)
    save(fig,'fig04_mentoria_individual')
    record = dict(fuente=str(SOURCE.relative_to(ROOT)),fuente_sha256=sha(SOURCE),
                  generador_sha256=sha(Path(__file__)),nuevas_optimizaciones=False,
                  figuras_sha256={str(p.relative_to(ROOT)):sha(p) for p in sorted(OUT.iterdir()) if p.suffix in ('.png','.svg')})
    (OUT/'procedencia.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(f'Generadas 3 figuras en PNG y SVG: {OUT.relative_to(ROOT)}')


if __name__=='__main__':
    main()
