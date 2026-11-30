"""Pixel coordinates are top-down, including for the lower (right-eye) half."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / 'cache/v3/quest360'
DELIVERY = ROOT / 'release/亚洲一号 - 成片与图片/Quest 3 · 立体全景'
QUAY03_NO_MIST = 'quay03_no_mist'
TITLES = {'gallery': '01 轴心联廊', 'tea': '02 西院晚茶', 'ferry': '03 绿荫渡口',
          'bridge': '04 两潭桥下', 'escort': '05 木星下的接驳船', 'freight': '06 外壳货泊位',
          'market_lane': '07 高楼下的街摊', 'court_lane': '08 两潭住宅街',
          'east_roof': '09 东院楼顶', 'skywalk': '10 塔楼空中连廊',
          'crossing': '11 城区十字路口', 'tower_roof': '12 高塔天台',
          'market_detail': '07 高楼下的街摊 · 街区新版', 'roof_detail': '12 高塔天台 · 街区新版',
          'book_arcade': '13 街角书店', 'print_loggia': '14 版画工坊外廊',
          'crossing_detail': '11 城区十字路口 · 街区新版', 'cycle_works': '15 单车工房',
          'gallery_aisle': '01 轴心联廊 · 通道精修版',
          'quay03': '南埠 03 滨水步道', 'quay09': '南埠 09 北岸侧望鹭汀桥',
          'quay10': '南埠 10 桥港路口 · 双塔连廊', 'quay11': '南埠 11 市集里 · 交易大厅街口'}
QUAY_SHOTS = ('quay03', 'quay09', 'quay10', 'quay11')
NO_MIST_VIEWS = {f'{view}_no_mist': view for view in QUAY_SHOTS}
TITLES.update({shot: f'{TITLES[view]} · 无距离雾' for shot, view in NO_MIST_VIEWS.items()})
WINDOWS_SHOTS = ('gallery', 'tea', 'ferry')
DISTRICT_SHOTS = ('market_detail','roof_detail','book_arcade','print_loggia','crossing_detail','cycle_works')
EYES = ('left', 'right')
WIDTH = 16384


def tiles(width):
    """Use native render-border tiles with a denoiser halo on every interior edge."""
    height = width // 2
    divisions = 4 if width >= 8192 else 1
    halo = 96 if divisions > 1 else 0
    for row in range(divisions):
        for column in range(divisions):
            x0, x1 = column*width//divisions, (column+1)*width//divisions
            y0, y1 = row*height//divisions, (row+1)*height//divisions
            core = x0, y0, x1, y1
            expanded = max(0,x0-halo), max(0,y0-halo), min(width,x1+halo), min(height,y1+halo)
            yield f'r{row}c{column}', core, expanded


def eye_directory(shot, width, eye):
    return CACHE / f'{width}' / shot / eye
