"""Shared New Computer Modern typography and the author's six-color palette."""
from pathlib import Path
import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

PALETTE = {
    'palladian': '#EEE9DF',
    'oatmeal': '#C9C1B1',
    'blue_fantastic': '#2C3B4D',
    'burning_flame': '#FFB162',
    'truffle_trouble': '#A35139',
    'abyssal': '#1B2632',
}
INK = PALETTE['abyssal']
COL = {
    'h1': PALETTE['blue_fantastic'],
    'h4': PALETTE['burning_flame'],
    'h8': PALETTE['truffle_trouble'],
    'fluid': INK,
    'source': INK,
    'rr': PALETTE['blue_fantastic'],
    'wrr': PALETTE['truffle_trouble'],
    'jsw': INK,
}
LINE = {'h1': '-', 'h4': '--', 'h8': '-.', 'fluid': ':'}
MARKER = {'h1': 'o', 'h4': 'D', 'h8': '^', 'fluid': 's'}
WORK_CMAP = LinearSegmentedColormap.from_list('author_work_units', [
    PALETTE[k] for k in ('palladian', 'burning_flame', 'truffle_trouble',
                         'blue_fantastic', 'abyssal')
])
WORK_CMAP.set_bad(PALETTE['oatmeal'])


def configure():
    """Register bundled, unmodified fonts; never silently use a system substitute."""
    folder = Path(__file__).resolve().parents[1] / 'fonts' / 'newcm'
    files = ['NewCM08-Regular.otf', 'NewCM08-Italic.otf',
             'NewCM10-Bold.otf', 'NewCM10-BoldItalic.otf']
    for name in files:
        path = folder / name
        if not path.is_file():
            raise FileNotFoundError(f'Required NewCM font missing: {path}')
        font_manager.fontManager.addfont(str(path))
    regular = font_manager.FontProperties(fname=str(folder / files[0])).get_name()
    bold = font_manager.FontProperties(fname=str(folder / files[2])).get_name()
    mpl.rcParams.update({
        'font.family': regular, 'font.serif': [regular], 'font.size': 8.5,
        'mathtext.fontset': 'custom', 'mathtext.rm': regular,
        'mathtext.it': f'{regular}:italic', 'mathtext.bf': f'{bold}:bold',
        'mathtext.bfit': f'{bold}:bold:italic', 'mathtext.cal': regular,
        'mathtext.sf': regular, 'mathtext.tt': regular, 'mathtext.fallback': None,
        'axes.labelsize': 8.5, 'axes.titlesize': 9, 'legend.fontsize': 7.3,
        'xtick.labelsize': 8, 'ytick.labelsize': 8,
        'figure.facecolor': '#FFFFFF',
        'axes.facecolor': '#FFFFFF', 'savefig.facecolor': 'auto',
        'text.color': INK, 'axes.labelcolor': INK, 'axes.edgecolor': INK,
        'xtick.color': INK, 'ytick.color': INK,
        'axes.spines.top': False, 'axes.spines.right': False,
        'axes.linewidth': .6, 'axes.axisbelow': True,
        'grid.color': PALETTE['oatmeal'], 'grid.alpha': .65, 'grid.linewidth': .5,
        'patch.edgecolor': INK, 'lines.markeredgecolor': INK,
        'lines.markeredgewidth': .45,
        'pdf.fonttype': 42, 'ps.fonttype': 42, 'savefig.dpi': 220,
    })
    return regular
