"""Build resources use the same feature switch as the ARM sources."""
import re
from pathlib import Path
TEXT=(Path(__file__).resolve().parents[1]/'src/mod_features.h').read_text()
CROPS_ENABLED=bool(int(re.search(r'^#define WW_CROPS_ENABLED ([01])$',TEXT,re.M)[1]))
