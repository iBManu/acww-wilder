"""Resolve regional item/furniture tables without inventing language folders."""
from pathlib import Path


def languages(src):
    return [lang for lang in ('ENG','FRN','GER','ITA','SPN') if (src/'script'/lang).is_dir()]


def table_path(src, group, lang, filename):
    localized = Path(group)/lang/filename
    if (src/localized).is_file():
        return localized
    shared = Path(group)/filename
    if lang == 'ENG' and (src/shared).is_file():
        return shared
    raise FileNotFoundError(f'Missing regional table: {localized}')


def item_name_offset(src):
    return 3 if (src/'item_info/ENG/dma.bin').exists() else 2
