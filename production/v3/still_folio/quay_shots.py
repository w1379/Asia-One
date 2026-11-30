"""Print order and native plate sizes for the South Bank twilight photographs."""

SHOTS = {
    'bank_front': (7, '北岸商埠', 2048, 1024),
    'luting_arch': (8, '鹭汀桥之暮', 2048, 1280),
    'trading_floor': (9, '交易大厅', 2048, 1536),
    'skybridge': (10, '双塔之间', 1536, 2048),
    'quay_arcade': (11, '北岸拱廊', 2048, 1366),
    'market_evening': (12, '市集里的晚市', 2048, 1366),
}

# The original six camera exposures remain available for rebuilding the shoot.
PRINT_SHOTS = {
    'park_entry': (7, '南岸公园入口', 2048, 1280),
    **{shot: specs for shot, specs in SHOTS.items() if shot != 'bank_front'},
}
