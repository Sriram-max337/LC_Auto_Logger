import logging
import logging.handlers
import os

def setup_logging():
    os.makedirs("logs", exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),  # prints to console too
            logging.handlers.RotatingFileHandler(
                "logs/app.log",
                maxBytes=5_000_000,  # 5MB per file
                backupCount=3         # keep 3 old files, auto-delete older
            )
        ]
    )