from threading import Thread
from app import create_app
from app.engine import start_engine
from config import CONFIG

def main():
    # start worker kamera
    start_engine()

    # start Flask
    app = create_app()
    app.run(host=CONFIG.host, port=CONFIG.port, debug=False)

if __name__ == "__main__":
    main()
