import sys
from pathlib import Path
from loguru import logger
from platformdirs import user_log_dir

def configure_logging():
    log_dir=Path(user_log_dir("AndreaAIStudio","AndreaAIStudio"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file=log_dir/"andrea-ai-studio.log"
    logger.remove()
    logger.add(sys.stderr, level="INFO", enqueue=True)
    logger.add(log_file, level="DEBUG", rotation="5 MB", retention=5, compression="zip", enqueue=True, encoding="utf-8")
    logger.info("Andrea AI Studio avviato")
    return log_file
