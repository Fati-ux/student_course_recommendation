from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
dest = root / '.env'
if dest.exists():
    print('Existing .env preserved.')
else:
    dest.write_text((root / '.env.example').read_text().replace('REPLACE_WITH_GENERATED_PASSWORD', secrets.token_urlsafe(24)))
    print('Created .env with generated development password. Keep it private.')
