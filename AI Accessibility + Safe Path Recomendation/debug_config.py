import config
print('config file:', config.__file__)
print('attrs:', [name for name in dir(config) if 'GOOGLE' in name or 'DIRECTIONS' in name])
print('has key:', hasattr(config, 'GOOGLE_MAPS_API_KEY'))
print('key value:', getattr(config, 'GOOGLE_MAPS_API_KEY', 'MISSING'))
print('dir:', [name for name in dir(config) if '_' not in name])
