import threading
from pathlib import Path
import uvicorn
from llama_cpp.server.app import create_app
from llama_cpp.server.settings import Settings


def start_llm_server(
    model_path: str,
    port: int,
    n_ctx: int,
    n_threads: int,
) -> threading.Thread:
    """
    Start llama_cpp.server using Python code directly.
    
    Args:
        model_path: Path to the model file
        port: Port to run the server on
        n_ctx: Context window size
        n_threads: Number of threads
        
    Returns:
        Thread instance running the server
    """
    # Configure server settings
    settings = Settings(
        model=str(Path(model_path).expanduser()),
        n_ctx=n_ctx,
        n_threads=n_threads,
    )
    
    # Create FastAPI app
    app = create_app(settings=settings)
    
    # Create and configure uvicorn server config
    config = uvicorn.Config(
        app=app,
        host="0.0.0.0",
        port=port,
        log_level="info",
    )
    server = uvicorn.Server(config)
    
    # Run server in a separate thread
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    
    return thread


