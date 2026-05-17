from app.bot import build_application
from app.database import init_db

if __name__ == '__main__':
    init_db()
    app = build_application()
    app.run_polling()
