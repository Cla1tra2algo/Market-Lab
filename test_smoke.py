import sys

# Provide a minimal questionary stub when running tests in environments
# where the real `questionary` package is not installed.
class _QStub:
    def text(self, *a, **k):
        return type('R', (), {'ask': lambda self: ''})()
    def confirm(self, *a, **k):
        return type('R', (), {'ask': lambda self: False})()
    def print(self, *a, **k):
        pass

sys.modules.setdefault('questionary', _QStub())

from manage_custom_indic_event_service import register_custom_module
from database import MarketLabDataBase

# Smoke test: validate and dry-run register a custom module

def run():
    db = MarketLabDataBase(':memory:')
    db.create_database('TEST', '1m')
    ok, msg = register_custom_module(db, 'custom_indicators.py', 'indicator_dict', 'event_dict', dry_run=True)
    print('DRY RUN OK:', ok, 'MSG:', msg)

    # Now perform actual registration to in-memory DB (no file backup)
    ok2, msg2 = register_custom_module(db, 'custom_indicators.py', 'indicator_dict', 'event_dict', dry_run=False, backup=False)
    print('REGISTER OK:', ok2, 'MSG:', msg2)

if __name__ == '__main__':
    run()
